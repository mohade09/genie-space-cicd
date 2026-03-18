# Genie Space CI/CD

Deploy and manage a Databricks Genie Space as code using GitHub Actions and the REST API.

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

## Quick Start

### Manual Deploy

```bash
export DATABRICKS_HOST="https://your-workspace.cloud.databricks.com"
export DATABRICKS_TOKEN="your-token"
export WAREHOUSE_ID="your-warehouse-id"
export CATALOG="your-catalog"
export SCHEMA="gold"
export SPACE_TITLE="Gold Sales & Customer Analytics"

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

## What Gets Deployed

The Genie Space is configured with:

- **Tables**: `dim_customers`, `dim_orders`, `fact_daily_sales`, `fact_customer_360`
- **General instructions**: Revenue definitions, date defaults, formatting rules, customer metric definitions
- **Sample questions**: 8 curated questions to guide users

## Customizing

- **Tables**: Edit the `genie_payload()` function in `deploy_genie.py`
- **Instructions**: Edit the `GENERAL_INSTRUCTIONS` list in `deploy_genie.py`
- **Sample questions**: Edit the `SAMPLE_QUESTIONS` list in `deploy_genie.py`
- **Per-environment config**: Edit the `env` blocks in `deploy.yml`
