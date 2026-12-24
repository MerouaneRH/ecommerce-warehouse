"""Load one batch into a DuckDB file instead of Snowflake, to develop and test dbt for free."""

from pathlib import Path

import duckdb

from ingestion.replay import landing_file
from ingestion.tables import check_batch, tables_of


def load_local(database: Path, batch: str, landing: Path) -> dict[str, int]:
    """Same result as load.py: the rows of this batch are replaced in one transaction."""
    check_batch(batch)
    database.parent.mkdir(parents=True, exist_ok=True)
    rows = {}
    with duckdb.connect(str(database)) as connection:
        connection.execute("begin")
        connection.execute("create schema if not exists raw")
        for table in tables_of(batch):
            columns = ", ".join(f"{name} {kind}" for name, kind in table.columns.items())
            connection.execute(
                f"create table if not exists raw.{table.name} "
                f"(_batch varchar not null, {columns}, _loaded_at timestamptz not null)"
            )
            connection.execute(f"delete from raw.{table.name} where _batch = ?", [batch])
            connection.execute(
                f"insert into raw.{table.name} by name "
                "select *, now() as _loaded_at from read_parquet($path)",
                {"path": str(landing_file(landing, batch, table))},
            )
            count = f"select count(*) from raw.{table.name} where _batch = ?"
            rows[table.name] = connection.execute(count, [batch]).fetchall()[0][0]
        connection.execute("commit")
    return rows
