import os
import sys

import gitlab
from dotenv import load_dotenv
from gitlab.v4.objects import Project

_ = load_dotenv()


def main():
    print("GitLab Migration Tool")

    source_url = os.getenv("SOURCE_URL")
    source_token = os.getenv("SOURCE_TOKEN")
    dest_url = os.getenv("DEST_URL")
    dest_token = os.getenv("DEST_TOKEN")

    if not all([source_url, source_token, dest_url, dest_token]):
        print(
            "Error: .env file missing SOURCE_URL, SOURCE_TOKEN, DEST_URL, or DEST_TOKEN."
        )
        return

    source_gl = get_connection("SOURCE", str(source_url), str(source_token))
    dest_gl = get_connection("DESTINATION", str(dest_url), str(dest_token))

    projects = select_projects(source_gl)
    if not projects:
        print("No projects selected. Exiting.")
        return

    # Check for default namespace in .env
    env_namespace = os.getenv("DEST_NAMESPACE")
    if env_namespace:
        namespace = env_namespace
        print(f"Using namespace from .env: {namespace}")
    else:
        namespace = select_destination(dest_gl)

    if not namespace:
        print("No namespace selected. Exiting.")
        return

    run_import(source_gl, dest_gl, projects, namespace)


def get_connection(label: str, url: str, token: str) -> gitlab.Gitlab:
    gl = gitlab.Gitlab(url, private_token=token)
    if test_connection(gl):
        print(f"Connected to {label}: {gl.url}")
        return gl
    else:
        print(f"Failed to connect to {label}. Check .env file.")
        sys.exit(1)


def test_connection(gl: gitlab.Gitlab) -> bool:
    try:
        # Verify authentication and populate gl.user
        gl.auth()
        # Verify project access
        return gl.user is not None
    except gitlab.GitlabError as e:
        print(f"Couldn't connect: {e}")
        return False


def select_projects(gl: gitlab.Gitlab) -> list[Project]:
    print("\nFetching owned projects...")
    projects = gl.projects.list(owned=True, all=True, order_by="name")

    if not projects:
        print("No projects found.")
        return []

    print(f"{'ID':<10} {'PATH'}")
    print("-" * 50)
    for p in projects:
        print(f"{p.id:<10} {p.path_with_namespace}")

    selection = input("\nEnter Project IDs to import (comma-separated): ").strip()
    if not selection:
        return []

    selected_ids = [int(x.strip()) for x in selection.split(",")]
    return [p for p in projects if p.id in selected_ids]


def select_destination(gl: gitlab.Gitlab) -> str:
    print("\n--- DESTINATION NAMESPACE ---")
    print("1. Personal Namespace (Default)")
    print("2. Choose from Groups")

    choice = input("Select option (1/2): ").strip() or "1"

    if choice == "1":
        # gl.user.username is the personal namespace path
        return gl.user.username

    groups = gl.groups.list(owned=True, all=True)
    if not groups:
        print("No owned groups found. Falling back to personal namespace.")
        return gl.user.username

    print(f"{'ID':<10} {'FULL PATH'}")
    print("-" * 50)
    for g in groups:
        print(f"{g.id:<10} {g.full_path}")

    while True:
        group_id = input("Enter Group ID: ").strip()
        if not group_id:
            return gl.user.username

        try:
            group_id = int(group_id)
            group = next((g for g in groups if g.id == group_id), None)
            if group:
                return group.full_path
        except ValueError:
            pass

        print("Invalid Group ID. Try again.")


def run_import(
    source_gl: gitlab.Gitlab,
    dest_gl: gitlab.Gitlab,
    projects: list[Project],
    namespace: str,
):
    print("\n--- IMPORT SUMMARY ---")
    print(f"Target Namespace: {namespace}")
    print("Projects to Import:")
    for p in projects:
        print(
            f" - {source_gl.url}/{p.path_with_namespace} -> {dest_gl.url}/{namespace}/{p.path}"
        )

    confirm = input("Start import? (y/n): ").strip().lower()
    if confirm != "y":
        print("Import cancelled.")
        return

    entities: list[dict[str, str]] = []
    for p in projects:
        entities.append(
            {
                "source_full_path": p.path_with_namespace,
                "source_type": "project_entity",
                "destination_slug": p.path,
                "destination_namespace": namespace,
            }
        )

    configuration = {"url": source_gl.url, "access_token": source_gl.private_token}

    try:
        migration = dest_gl.bulk_imports.create(
            {"configuration": configuration, "entities": entities}
        )
        print(f"\nMigration created. ID: {migration.id}")
        print(f"Initial Status: {migration.status}")
        print(
            "Note: Import is asynchronous. Check status in GitLab Admin > Bulk Imports."
        )

    except gitlab.GitlabError as e:
        print(f"Import failed: {e}")


if __name__ == "__main__":
    main()
