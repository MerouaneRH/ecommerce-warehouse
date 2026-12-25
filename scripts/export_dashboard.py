"""Copy the three tables of the dashboard from Snowflake to dashboard/exports.

They only hold totals. The dashboard reads these files, so it needs no Snowflake account.
Run: SNOWFLAKE_ACCOUNT=ORG-ACCOUNT uv run python scripts/export_dashboard.py
"""

import csv
from pathlib import Path

from ingestion.warehouse import connect

FOLDER = Path(__file__).parents[1] / "dashboard" / "exports"
TABLES = {
    "monthly_sales": "select * from MARTS.mart_monthly_sales order by month_start",
    "delivery_by_state": "select * from MARTS.mart_delivery_by_state order by state_code",
    "score_by_delay": "select * from MARTS.mart_score_by_delay order by delay_rank",
}


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    with connect("ECOM_TRANSFORMER_SVC") as connection:
        cursor = connection.cursor()
        for name, query in TABLES.items():
            cursor.execute(query)
            rows = cursor.fetchall()
            with (FOLDER / f"{name}.csv").open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file, lineterminator="\n")
                writer.writerow(column[0].lower() for column in cursor.description)
                writer.writerows(rows)
            print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
