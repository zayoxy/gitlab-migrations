# glmigrations

Migrate projects between two GitLab instances using GitLab's Bulk Import API.

## Setup

```bash
cp .env.example .env
# edit .env with your credentials
```

## Usage

```bash
uv run glmigrations
```

## Config (.env)

| Variable        | Description                                    |
|-----------------|------------------------------------------------|
| `SOURCE_URL`    | Source GitLab URL                              |
| `SOURCE_TOKEN`  | Source GitLab access token (api scope)         |
| `DEST_URL`      | Destination GitLab URL                         |
| `DEST_TOKEN`    | Destination GitLab access token (api scope)    |
| `DEST_NAMESPACE`| (Optional) Default destination namespace/group |

`.env` is gitignored. Create it from `.env.example`.
