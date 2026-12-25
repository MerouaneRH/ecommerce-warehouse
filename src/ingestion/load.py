"""Load one batch into the RAW schema of Snowflake. Loading it twice changes nothing.

The rows of the batch are deleted, then copied again, in one transaction: a failure in the middle
leaves the former rows in place. Do not load the same batch twice at the same time: the DAG runs
one batch after the other.

The months must come in order, without a gap: the customer versions of dbt depend on it. The first
month can be any month, and a month that is already there can be loaded again.
"""

from pathlib import Path

import duckdb

from ingestion.replay import landing_file
from ingestion.tables import REFERENCE, Table, check_batch, next_month, tables_of

STAGE = "RAW.LANDING"
SNOWFLAKE_TYPES = {"timestamp": "timestamp_ntz"}  # the other types have the same name
LOAD_LOG = (
    "create table if not exists RAW.LOAD_LOG (batch varchar not null, table_name varchar not null, "
    "row_count integer not null, loaded_at timestamp_ltz not null)"
)


class RejectedLoadError(RuntimeError):
    """A file or a month is missing, or Snowflake did not load every row."""


def _row_count(path: Path) -> int:
    if not path.exists():
        raise RejectedLoadError(f"{path} is missing: run the replay of this batch first")
    query = "select count(*) from read_parquet($path)"
    with duckdb.connect() as connection:
        return connection.execute(query, {"path": str(path)}).fetchall()[0][0]


def _create_table(cursor, table: Table) -> None:
    columns = ", ".join(
        f"{name} {SNOWFLAKE_TYPES.get(kind, kind)}" for name, kind in table.columns.items()
    )
    cursor.execute(
        f"create table if not exists RAW.{table.name} "
        f"(_batch varchar not null, {columns}, _loaded_at timestamp_ltz not null)"
    )


def _check_order(cursor, batch: str) -> None:
    cursor.execute("select distinct batch from RAW.LOAD_LOG where batch != %s", [REFERENCE])
    loaded = {row[0] for row in cursor.fetchall()}
    if loaded and batch not in loaded and batch != next_month(max(loaded)):
        raise RejectedLoadError(
            f"{batch} cannot be loaded: the next month is {next_month(max(loaded))}"
        )


def _upload(cursor, path: Path, batch: str) -> None:
    local = path.resolve().as_posix().replace("'", "\\'")
    cursor.execute(
        f"put 'file://{local}' '@{STAGE}/{batch}' auto_compress = false overwrite = true"
    )


def _replace_rows(cursor, table: Table, batch: str, expected: int) -> None:
    cursor.execute(f"delete from RAW.{table.name} where _batch = %s", [batch])
    if expected:
        cursor.execute(
            f"copy into RAW.{table.name} from '@{STAGE}/{batch}/{table.name}.parquet' "
            "file_format = (type = parquet use_vectorized_scanner = true use_logical_type = true) "
            "match_by_column_name = case_insensitive "
            "include_metadata = (_loaded_at = metadata$start_scan_time) "
            "force = true on_error = abort_statement"  # force: a reload copies the same file again
        )
    cursor.execute(f"select count(*) from RAW.{table.name} where _batch = %s", [batch])
    loaded = cursor.fetchall()[0][0]
    if loaded != expected:
        raise RejectedLoadError(f"{table.name} {batch}: {loaded} rows loaded, {expected} expected")
    cursor.execute(
        "insert into RAW.LOAD_LOG select %s, %s, %s, current_timestamp()",
        [batch, table.name, expected],
    )


def load(connection, batch: str, landing: Path) -> dict[str, int]:
    """Replace the rows of this batch in every table. Return the number of rows of each table."""
    check_batch(batch)
    tables = tables_of(batch)
    rows = {table.name: _row_count(landing_file(landing, batch, table)) for table in tables}
    cursor = connection.cursor()
    # Creating a table or uploading a file ends a transaction: both come first.
    cursor.execute(LOAD_LOG)
    if batch != REFERENCE:
        _check_order(cursor, batch)
    for table in tables:
        _create_table(cursor, table)
        _upload(cursor, landing_file(landing, batch, table), batch)
    cursor.execute("begin")
    try:
        for table in tables:
            _replace_rows(cursor, table, batch, rows[table.name])
    except BaseException:
        cursor.execute("rollback")
        raise
    cursor.execute("commit")
    return rows
