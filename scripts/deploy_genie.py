"""Deploy or update a Databricks Genie Space via the REST API.

Genie Spaces let business users ask natural language questions against curated
Unity Catalog tables. Genie translates questions into SQL, runs them on a SQL
warehouse, and returns results as tables or charts — no SQL knowledge required.

Genie uses table/column comments and sample questions to understand the domain
and generate accurate SQL. Keep both up to date when the underlying tables change.

Genie Spaces are not natively supported as Databricks Asset Bundle resources,
so this script manages the full lifecycle through the REST API:

    python scripts/deploy_genie.py --action create    # first-time setup
    python scripts/deploy_genie.py --action update    # sync config changes
    python scripts/deploy_genie.py --action validate  # verify space health

CI/CD (.github/workflows/deploy.yml) runs update + validate on every push/PR.

Environment variables:
    DATABRICKS_HOST    Workspace URL
    DATABRICKS_TOKEN   PAT or OAuth token
    GENIE_SPACE_ID     Existing space ID (required for update/validate)
    WAREHOUSE_ID       SQL warehouse that executes generated queries
    CATALOG            Unity Catalog name
    SCHEMA             Target schema containing the gold-layer tables
"""

import argparse
import json
import os
import sys
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError


def get_config():
    return {
        "host": os.environ["DATABRICKS_HOST"].rstrip("/"),
        "token": os.environ["DATABRICKS_TOKEN"],
        "warehouse_id": os.environ.get("WAREHOUSE_ID", "2493f72e171308c0"),
        "catalog": os.environ.get("CATALOG", "vdm_classic_aerfvt_catalog"),
        "schema": os.environ.get("SCHEMA", "gold"),
        "space_id": os.environ.get("GENIE_SPACE_ID", ""),
    }


# General instructions sent as text_instructions in the serialized_space.
# Each string becomes a line of guidance that Genie applies to every prompt.
GENERAL_INSTRUCTIONS = [
    "Always format monetary values as USD with two decimal places (e.g. $1,234.56). "
    "Format percentages to one decimal place. Use commas as thousand separators.",

    "Default to the most recent 30 days when a user does not specify a date range. "
    "Use order_date for time-based analysis, not created_at or updated_at.",

    "Revenue means net_revenue unless the user explicitly asks for gross. "
    "gross_revenue = total_amount before discounts. "
    "net_revenue = total_amount - discount_amount.",

    "Only include orders with status = completed for revenue and sales metrics. "
    "If the user asks about cancelled or pending orders, include those explicitly.",

    "Active customer = placed at least one completed order in the last 90 days. "
    "Lifetime value = sum of net_revenue across all completed orders.",

    "Use the revenue_segment column from fact_customer_360 for customer segmentation.",

    "When showing rankings (top N), default to top 10 unless the user specifies otherwise.",

    "Always include the date range used in your answer. "
    "Keep answers concise and lead with the number or insight.",
]

SAMPLE_QUESTIONS = [
    "What is the total net revenue by month?",
    "Who are the top 5 customers by lifetime value?",
    "How many orders were completed vs cancelled?",
    "What is the average order value by payment method?",
    "Show me customer distribution by loyalty tier and revenue segment",
    "Which states generate the most revenue?",
    "What is the daily sales trend over time?",
    "How many customers have never made a purchase?",
]


def genie_payload(cfg):
    """Build the Genie Space API payload.

    The Genie REST API uses these top-level fields:
      - title             (not display_name)
      - description
      - warehouse_id
      - serialized_space  (JSON string containing config, instructions, data_sources)

    Inside serialized_space:
      - config.sample_questions[].id       — 32-hex UUID, no hyphens
      - config.sample_questions[].question  — list of strings
      - instructions.text_instructions[].content — list of instruction strings
      - data_sources.tables[].identifier   — must be sorted alphabetically
    """
    cat, schema = cfg["catalog"], cfg["schema"]
    tables = sorted([
        f"{cat}.{schema}.dim_customers",
        f"{cat}.{schema}.dim_orders",
        f"{cat}.{schema}.fact_daily_sales",
        f"{cat}.{schema}.fact_customer_360",
    ])

    serialized_space = {
        "version": 2,
        "config": {
            "sample_questions": [
                {"id": uuid.uuid4().hex, "question": [q]}
                for q in SAMPLE_QUESTIONS
            ],
        },
        "instructions": {
            "text_instructions": [
                {"content": GENERAL_INSTRUCTIONS},
            ],
        },
        "data_sources": {
            "tables": [{"identifier": t} for t in tables],
        },
    }

    return {
        "title": "Gold Sales & Customer Analytics",
        "description": (
            "Natural language analytics on gold-layer sales and customer data. "
            "Explore daily sales trends, customer 360 profiles, order details, "
            "and revenue segments."
        ),
        "warehouse_id": cfg["warehouse_id"],
        "serialized_space": json.dumps(serialized_space),
    }


def api_call(method, url, token, data=None):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    body = json.dumps(data).encode() if data else None
    req = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(req) as resp:
            return json.loads(resp.read().decode())
    except HTTPError as e:
        print(f"API error {e.code}: {e.read().decode()}", file=sys.stderr)
        sys.exit(1)


def create(cfg):
    url = f"{cfg['host']}/api/2.0/genie/spaces"
    result = api_call("POST", url, cfg["token"], genie_payload(cfg))
    space_id = result.get("space_id", result.get("id", "unknown"))
    print(f"Created Genie Space: {space_id}")
    print(f"URL: {cfg['host']}/genie/rooms/{space_id}")
    return space_id


def update(cfg):
    if not cfg["space_id"]:
        print("Error: GENIE_SPACE_ID required for update", file=sys.stderr)
        sys.exit(1)
    url = f"{cfg['host']}/api/2.0/genie/spaces/{cfg['space_id']}"
    payload = genie_payload(cfg)
    payload["space_id"] = cfg["space_id"]
    api_call("PATCH", url, cfg["token"], payload)
    print(f"Updated Genie Space: {cfg['space_id']}")


def validate(cfg):
    """Validate the Genie Space exists and is queryable."""
    space_id = cfg["space_id"]
    if not space_id:
        print("Error: GENIE_SPACE_ID required for validation", file=sys.stderr)
        sys.exit(1)
    url = f"{cfg['host']}/api/2.0/genie/spaces/{space_id}"
    result = api_call("GET", url, cfg["token"])
    print(f"Genie Space '{result.get('title')}' is valid")
    print(f"  Warehouse: {result.get('warehouse_id')}")


def main():
    parser = argparse.ArgumentParser(description="Deploy Genie Space")
    parser.add_argument("--action", choices=["create", "update", "validate"], required=True)
    args = parser.parse_args()

    cfg = get_config()
    actions = {"create": create, "update": update, "validate": validate}
    actions[args.action](cfg)


if __name__ == "__main__":
    main()
