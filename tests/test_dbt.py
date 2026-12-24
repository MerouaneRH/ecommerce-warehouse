"""Run the dbt project on the fictitious shop, month after month, as Airflow does."""

import os
import shutil
import subprocess
from pathlib import Path

import duckdb
import pytest

from ingestion.local import load_local
from ingestion.replay import replay

PROJECT = Path(__file__).parents[1] / "dbt"
ORDERS = """
    select order_id, order_status, is_late, customer_key, items_amount, paid_amount, review_score
    from marts.fct_orders order by order_id
"""


@pytest.fixture
def warehouse(shop, tmp_path):
    database, landing = tmp_path / "shop.duckdb", tmp_path / "landing"

    def dbt_build(*options: str, fails: str | None = None) -> None:
        command = [shutil.which("dbt"), "build", "--profiles-dir", ".", *options]
        command += ["--target-path", str(tmp_path / "target"), "--log-path", str(tmp_path / "logs")]
        environment = os.environ | {"DBT_TARGET": "local", "DBT_DUCKDB_PATH": str(database)}
        done = subprocess.run(  # noqa: S603
            command, cwd=PROJECT, env=environment, capture_output=True, text=True
        )
        assert (done.returncode == 0) == (fails is None), done.stdout[-3000:]
        assert fails is None or f"in test {fails}" in done.stdout

    def load(batch: str) -> None:
        replay(batch, shop, landing)
        load_local(database, batch, landing)

    def query(sql: str) -> list[tuple]:
        with duckdb.connect(str(database), read_only=True) as connection:
            return connection.execute(sql).fetchall()

    return load, dbt_build, query


def test_the_facts_follow_the_orders_month_after_month(warehouse):
    load, dbt_build, query = warehouse
    load("reference")
    load("2016-09")  # an empty month first: the empty tables must not block the next runs
    dbt_build()
    assert query(ORDERS) == []

    load("2017-01")
    dbt_build()
    fast = ("fast", "delivered", False, "u2-1", 10.10, 11.40, None)
    assert [tuple(map(_plain, row)) for row in query(ORDERS)] == [
        fast,
        ("slow", "approved", None, "u1-1", 58.90, 72.19, None),
    ]

    load("2017-02")
    dbt_build()
    load("2017-03")
    dbt_build()
    # "slow" was delivered late and reviewed in March. "cancelled" was bought by the same person
    # as "slow", from another address.
    expected = [
        ("cancelled", "canceled", None, "u1-2", 0, 0, 1),
        fast,
        ("odd", "shipped", None, "u4-1", 0, 0, None),
        ("slow", "delivered", True, "u1-1", 58.90, 72.19, 2),
    ]
    assert [tuple(map(_plain, row)) for row in query(ORDERS)] == expected

    # Loading an old month again, then rebuilding everything, gives the same result.
    load("2017-01")
    dbt_build()
    assert [tuple(map(_plain, row)) for row in query(ORDERS)] == expected
    dbt_build("--full-refresh")
    assert [tuple(map(_plain, row)) for row in query(ORDERS)] == expected


def test_months_loaded_in_the_wrong_order_are_detected(warehouse):
    load, dbt_build, query = warehouse
    load("reference")
    load("2017-02")
    # "slow" changed in February, but its customer and its items came in January.
    dbt_build(fails="assert_facts_match_the_source")
    load("2017-01")
    # January gives a new first address to a known person: "cancelled" has a wrong version number.
    dbt_build(fails="assert_orders_point_to_the_right_address")
    dbt_build("--full-refresh")
    keys = dict(query("select order_id, customer_key from marts.fct_orders"))
    assert (keys["slow"], keys["cancelled"]) == ("u1-1", "u1-2")


def _plain(value):
    return float(value) if hasattr(value, "as_tuple") else value
