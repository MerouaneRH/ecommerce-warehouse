"""The page must run, and its figures must be those of the source."""

from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

DASHBOARD = Path(__file__).parents[1] / "dashboard"


def test_the_page_shows_the_known_totals():
    page = AppTest.from_file(str(DASHBOARD / "app.py"), default_timeout=30).run()
    assert not page.exception
    assert {tile.label: tile.value for tile in page.metric} == {
        "Orders sold": "98,207",
        "Products sold": "R$ 13.5M",
        "Delivered late": "6.8%",
        "Score when late": "2.27 / 5",
    }


def test_the_exports_agree_with_each_other():
    states = pd.read_csv(DASHBOARD / "exports" / "delivery_by_state.csv")
    delays = pd.read_csv(DASHBOARD / "exports" / "score_by_delay.csv")
    assert len(states) == 27
    assert states["delivered_order_count"].sum() == delays["order_count"].sum() == 96470
    assert (
        states["late_order_count"].sum() == delays[delays["is_late"]]["order_count"].sum() == 6534
    )
