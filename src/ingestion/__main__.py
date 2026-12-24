"""python -m ingestion replay 2017-01, then python -m ingestion load 2017-01.

load-local fills dbt/target/local.duckdb instead of Snowflake.
A batch is a month, or 'reference' for the products, sellers, zip codes and category names.
"""

import argparse
import os
from pathlib import Path

from ingestion.load import load
from ingestion.local import load_local
from ingestion.replay import replay
from ingestion.warehouse import connect


def main() -> None:
    parser = argparse.ArgumentParser(prog="ingestion", description=__doc__)
    parser.add_argument("step", choices=["replay", "load", "load-local"])
    parser.add_argument("batch", nargs="+", help="reference, or a month such as 2017-01")
    arguments = parser.parse_args()
    data = Path(os.environ.get("DATA_FOLDER", "data"))
    for batch in arguments.batch:
        if arguments.step == "replay":
            rows = replay(batch, data / "olist", data / "landing")
        elif arguments.step == "load-local":
            rows = load_local(Path("dbt/target/local.duckdb"), batch, data / "landing")
        else:
            with connect() as connection:
                rows = load(connection, batch, data / "landing")
        counts = ", ".join(f"{name} {count}" for name, count in rows.items())
        print(f"{arguments.step} {batch}: {counts}")


if __name__ == "__main__":
    main()
