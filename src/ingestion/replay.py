"""Rebuild what the shop would have sent at the end of each month. This is a simulation.

Olist is a fixed extract: it only shows the final state of each order. An order bought in January
and delivered in February is sent twice here: in January without its delivery date, then in
February with it. Dates later than the end of the month are removed, and the status goes back to
what those dates allow.

Limit: the source does not date a cancellation. A cancelled order gets its final status in the
month of its last known date.
"""

from pathlib import Path

import duckdb

from ingestion.tables import REFERENCE, Table, check_batch, tables_of

# An order is sent in the month of its purchase, then in each month in which one of its dates falls.
# greatest() ignores missing dates.
ORDERS = """
with dated as (
    select
        *,
        greatest(
            order_purchase_timestamp, order_approved_at,
            order_delivered_carrier_date, order_delivered_customer_date
        ) as last_event_at
    from source
)
select
    order_id,
    customer_id,
    case
        when last_event_at < $month_end then order_status
        when order_delivered_carrier_date < $month_end then 'shipped'
        when order_approved_at < $month_end then 'approved'
        else 'created'
    end as order_status,
    order_purchase_timestamp,
    case when order_approved_at < $month_end then order_approved_at end as order_approved_at,
    case when order_delivered_carrier_date < $month_end then order_delivered_carrier_date end
        as order_delivered_carrier_date,
    case when order_delivered_customer_date < $month_end then order_delivered_customer_date end
        as order_delivered_customer_date,
    order_estimated_delivery_date
from dated
where order_purchase_timestamp < $month_end
    and (
        order_purchase_timestamp >= $month_start
        or (order_approved_at >= $month_start and order_approved_at < $month_end)
        or (order_delivered_carrier_date >= $month_start
            and order_delivered_carrier_date < $month_end)
        or (order_delivered_customer_date >= $month_start
            and order_delivered_customer_date < $month_end)
    )
"""


def _csv(source: Path, name: str) -> str:
    """Read every column as text: DuckDB must not guess that a zip code is a number."""
    path = (source / name).as_posix().replace("'", "''")
    return f"read_csv('{path}', header = true, all_varchar = true, quote = '\"', escape = '\"')"


def _query(table: Table, source: Path) -> str:
    typed = ", ".join(f"{name}::{kind} as {name}" for name, kind in table.columns.items())
    rows = _csv(source, table.csv)
    if table.name == "orders":
        return f"with source as (select {typed} from {rows}) select * from ({ORDERS})"
    if table.arrives_on is None:
        return f"select {typed} from {rows}"
    key = "customer_id" if table.name == "customers" else "order_id"
    return f"""
        with purchases as (
            select {key}, order_purchase_timestamp::timestamp as purchased_at
            from {_csv(source, "olist_orders_dataset.csv")}
        ), arrivals as (
            select *, {table.arrives_on} as arrived_at
            from {rows} inner join purchases using ({key})
        )
        select {typed} from arrivals
        where arrived_at >= $month_start and arrived_at < $month_end
    """


def landing_file(landing: Path, batch: str, table: Table) -> Path:
    return landing / batch / f"{table.name}.parquet"


def replay(batch: str, source: Path, landing: Path) -> dict[str, int]:
    """Write one Parquet file per table for this batch. Return the number of rows of each one."""
    check_batch(batch)
    rows = {}
    with duckdb.connect() as connection:
        month = {}
        if batch != REFERENCE:
            bounds = "select $day::timestamp, $day::timestamp + interval 1 month"
            start, end = connection.execute(bounds, {"day": f"{batch}-01"}).fetchall()[0]
            month = {"month_start": start, "month_end": end}
        for table in tables_of(batch):
            path = landing_file(landing, batch, table)
            path.parent.mkdir(parents=True, exist_ok=True)
            # Sorted, so that the same source always gives the same rows in the same order.
            query = f"select '{batch}' as _batch, * from ({_query(table, source)}) order by all"
            connection.sql(query, params=month or None).write_parquet(str(path))
            count = connection.execute(
                "select count(*) from read_parquet($path)", {"path": str(path)}
            )
            rows[table.name] = count.fetchall()[0][0]
    return rows
