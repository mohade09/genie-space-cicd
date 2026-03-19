# Genie Space CI/CD <!-- v0.1.0 -->

A template for deploying and managing Databricks Genie Spaces as code using GitHub Actions and the REST API.

> **This is a template, not a production-ready deployment.** Do not deploy directly to a production environment. Fork this repo, customize the configuration (tables, instructions, sample questions, environment variables) for your use case, validate in a dev workspace, and only then promote to production.

## What is a Genie Space?

A Genie Space lets business users ask natural language questions against Unity Catalog tables. Genie translates questions into SQL, executes them on a SQL warehouse, and returns results as tables or charts — no SQL knowledge required.

## Project Structure

```
scripts/deploy_genie.py       # Deploy script (create, update, validate via REST API)
.github/workflows/deploy.yml  # CI/CD pipeline with dev/prod environments
tests/data_quality_checks.sql  # SQL data quality assertions
```

## How It Works

The deploy script (`deploy_genie.py`) manages the Genie Space lifecycle:

1. **Finds** the space by title (no hardcoded space ID needed)
2. **Creates** a new space if it doesn't exist, or **updates** the existing one
3. **Validates** the space is healthy and queryable

This makes deploys fully idempotent — run it as many times as you want.

## Getting Started

1. **Fork** this repo
2. **Customize** `deploy_genie.py` for your tables, instructions, and questions
3. **Deploy to dev** and validate the space works as expected
4. **Promote to production** once validated

### Manual Deploy

```bash
export DATABRICKS_HOST="https://your-workspace.cloud.databricks.com"
export DATABRICKS_TOKEN="your-token"
export WAREHOUSE_ID="your-warehouse-id"
export CATALOG="your-catalog"
export SCHEMA="gold"
export SPACE_TITLE="Your Genie Space Name"

python scripts/deploy_genie.py --action deploy
python scripts/deploy_genie.py --action validate
```

### CI/CD (GitHub Actions)

The workflow runs automatically:
- **Pull requests** deploy to dev
- **Push to main** deploys to production (with environment protection)

#### Required GitHub Secrets

| Secret | Description |
|--------|-------------|
| `DEV_DATABRICKS_HOST` | Dev workspace URL |
| `DEV_DATABRICKS_TOKEN` | Dev PAT or OAuth token |
| `PROD_DATABRICKS_HOST` | Prod workspace URL |
| `PROD_DATABRICKS_TOKEN` | Prod PAT or OAuth token |

## Configuration

All configuration is via environment variables, set per-environment in `deploy.yml`:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABRICKS_HOST` | Workspace URL | *required* |
| `DATABRICKS_TOKEN` | Auth token | *required* |
| `WAREHOUSE_ID` | SQL warehouse for queries | `2493f72e171308c0` |
| `CATALOG` | Unity Catalog name | `vdm_classic_aerfvt_catalog` |
| `SCHEMA` | Target schema (gold layer) | `gold` |
| `SPACE_TITLE` | Genie Space display name | `Gold Sales & Customer Analytics` |

## Genie Space REST API Reference

This template uses the following Databricks REST API endpoints. Refer to these when customizing the deploy script.

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/2.0/genie/spaces` | List all Genie Spaces (used to find space by title) |
| `POST` | `/api/2.0/genie/spaces` | Create a new Genie Space |
| `GET` | `/api/2.0/genie/spaces/{space_id}` | Get space details |
| `PATCH` | `/api/2.0/genie/spaces/{space_id}` | Update an existing space |

### Payload Structure

The API uses a `serialized_space` field (JSON string) for the space configuration:

```json
{
  "title": "Space Name",
  "description": "Space description",
  "warehouse_id": "your-warehouse-id",
  "serialized_space": "<JSON string — see structure below>"
}
```

#### serialized_space Structure

```json
{
  "version": 2,
  "config": {
    "sample_questions": [
      {
        "id": "<32-hex UUID, no hyphens>",
        "question": ["What is the total revenue?"]
      }
    ]
  },
  "instructions": {
    "text_instructions": [
      {
        "content": [
          "Instruction line 1",
          "Instruction line 2"
        ]
      }
    ]
  },
  "data_sources": {
    "tables": [
      { "identifier": "catalog.schema.table_name" }
    ]
  }
}
```

#### Key Constraints

- **`title`** — not `display_name`; the API uses `title`
- **`sample_questions[].id`** — must be a lowercase 32-hex UUID without hyphens
- **`data_sources.tables`** — must be sorted alphabetically by `identifier`
- **`instructions.text_instructions[].content`** — array of strings, each string is one instruction line

### Authentication

All requests require a `Bearer` token in the `Authorization` header:

```
Authorization: Bearer <your-databricks-token>
```

Use a Personal Access Token (PAT) or OAuth token with workspace-level access.

## Customizing

Before deploying, update these in `deploy_genie.py`:

- **Tables** — edit the table list in `genie_payload()` to match your Unity Catalog tables
- **General instructions** — edit `GENERAL_INSTRUCTIONS` to define business logic, formatting rules, and metric definitions for your domain
- **Sample questions** — edit `SAMPLE_QUESTIONS` with questions relevant to your data
- **Per-environment config** — edit the `env` blocks in `deploy.yml` to match your dev/prod workspaces
