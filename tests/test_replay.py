from pathlib import Path

import duckdb
import pytest

from ingestion.replay import landing_file, replay
from ingestion.tables import FIRST_MONTH, LAST_MONTH, TABLES, tables_of

REAL_SOURCE = Path(__file__).parents[1] / "data" / "olist"


def rows(landing: Path, batch: str, table: str, columns: str) -> list[tuple]:
    path = landing / batch / f"{table}.parquet"
    return duckdb.sql(f"select {columns} from read_parquet('{path}') order by all").fetchall()


def test_an_order_is_sent_again_each_month_it_changes(shop, tmp_path):
    landing = tmp_path / "landing"
    states = {}
    for batch in ("2017-01", "2017-02", "2017-03", "2017-04"):
        replay(batch, shop, landing)
        states[batch] = dict(rows(landing, batch, "orders", "order_id, order_status"))
    assert states == {
        "2017-01": {"slow": "approved", "fast": "delivered"},
        "2017-02": {"slow": "shipped", "cancelled": "canceled", "odd": "shipped"},
        "2017-03": {"slow": "delivered"},
        "2017-04": {},
    }


def test_no_date_comes_from_the_future(shop, tmp_path):
    replay("2017-01", shop, tmp_path)
    columns = "order_id, order_delivered_carrier_date, order_delivered_customer_date"
    assert rows(tmp_path, "2017-01", "orders", columns)[1] == ("slow", None, None)


def test_an_event_at_midnight_on_the_first_belongs_to_the_new_month(shop, tmp_path):
    replay("2017-02", shop, tmp_path)
    replay("2017-03", shop, tmp_path)
    columns = "order_id, order_delivered_customer_date is not null"
    assert ("slow", False) in rows(tmp_path, "2017-02", "orders", columns)
    assert rows(tmp_path, "2017-03", "orders", columns) == [("slow", True)]


def test_a_review_never_arrives_before_its_order(shop, tmp_path):
    for batch in ("2017-01", "2017-02", "2017-03"):
        replay(batch, shop, tmp_path)
    assert rows(tmp_path, "2017-01", "order_reviews", "review_id") == []
    assert rows(tmp_path, "2017-02", "order_reviews", "review_id") == [("r2",)]
    assert rows(tmp_path, "2017-03", "order_reviews", "review_id") == [("r1",)]


def test_the_text_of_the_reviews_is_never_written(shop, tmp_path):
    replay("2017-03", shop, tmp_path)
    path = tmp_path / "2017-03" / "order_reviews.parquet"
    names = duckdb.sql(f"select * from read_parquet('{path}')").columns
    assert not [name for name in names if "comment" in name]


def test_zip_codes_keep_their_first_zero(shop, tmp_path):
    replay("2017-01", shop, tmp_path)
    zips = rows(tmp_path, "2017-01", "customers", "customer_zip_code_prefix")
    assert zips == [("01310",), ("20040",)]


def test_an_empty_month_still_writes_its_files(shop, tmp_path):
    assert set(replay("2018-10", shop, tmp_path).values()) == {0}
    assert all(landing_file(tmp_path, "2018-10", table).exists() for table in tables_of("2018-10"))


@pytest.mark.parametrize("batch", ["2017-13", "2017-1", "2016-08", "2018-11", "../x", "'; drop"])
def test_an_unknown_batch_is_refused(shop, tmp_path, batch):
    with pytest.raises(ValueError, match="batch must be"):
        replay(batch, shop, tmp_path)


@pytest.mark.skipif(
    not REAL_SOURCE.exists(), reason="the real Olist files are not in the repository"
)
def test_the_replay_of_every_month_gives_back_the_source(tmp_path):
    """The last version of each order is the source, and the other tables lose no row."""
    years = [f"{year}-{month:02d}" for year in (2016, 2017, 2018) for month in range(1, 13)]
    for batch in ["reference", *(month for month in years if FIRST_MONTH <= month <= LAST_MONTH)]:
        replay(batch, REAL_SOURCE, tmp_path)
    for table in TABLES:
        typed = ", ".join(f"{name}::{kind} as {name}" for name, kind in table.columns.items())
        source = f"select {typed} from read_csv('{REAL_SOURCE / table.csv}', all_varchar = true)"
        replayed = f"from read_parquet('{tmp_path}/*/{table.name}.parquet')"
        if table.name == "orders":
            replayed += (
                " qualify row_number() over (partition by order_id order by _batch desc) = 1"
            )
        replayed = f"select {', '.join(table.columns)} {replayed}"
        lost = duckdb.sql(f"({source}) except all ({replayed})").fetchall()
        added = duckdb.sql(f"({replayed}) except all ({source})").fetchall()
        assert (table.name, len(lost), len(added)) == (table.name, 0, 0)
