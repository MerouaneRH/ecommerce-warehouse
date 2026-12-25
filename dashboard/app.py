"""One page on the Olist orders. Run: uv run streamlit run dashboard/app.py"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

EXPORTS = Path(__file__).parent / "exports"
FIRST_FULL_MONTH, LAST_FULL_MONTH = "2017-01-01", "2018-08-01"
SMALLEST_STATE = 500  # delivered orders: below, a few late parcels change the rate too much
FONT = "Source Sans, sans-serif"
# fmt: off
STATES = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão",
    "MG": "Minas Gerais", "MS": "Mato Grosso do Sul", "MT": "Mato Grosso", "PA": "Pará",
    "PB": "Paraíba", "PE": "Pernambuco", "PI": "Piauí", "PR": "Paraná", "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte", "RO": "Rondônia", "RR": "Roraima", "RS": "Rio Grande do Sul",
    "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo", "TO": "Tocantins",
}
# fmt: on

st.set_page_config(page_title="Olist orders", layout="centered")
DARK = st.context.theme.type == "dark"
INK, MUTED, TEXT, GRID = (
    ("#f2f2f2", "#7a7a7a", "#b5b5b5", "#2a2a2a")
    if DARK
    else ("#111111", "#a3a3a3", "#5c5c5c", "#ebebeb")
)


@st.cache_data
def read(name: str) -> pd.DataFrame:
    return pd.read_csv(EXPORTS / f"{name}.csv")


def show(chart: alt.Chart | alt.LayerChart, height: int) -> None:
    axis = {
        "labelColor": TEXT,
        "titleColor": TEXT,
        "gridColor": GRID,
        "labelFontSize": 12,
        "labelFont": FONT,
    }
    chart = (
        chart.properties(height=height)
        .configure_axis(domain=False, ticks=False, titleFontWeight="normal", **axis)
        .configure_axisX(labelPadding=8)
        .configure_view(stroke=None)
        .configure_text(font=FONT)
    )
    st.altair_chart(chart, width="stretch", theme=None)


def bars(**options) -> dict:
    return {"cornerRadiusEnd": 4, "size": 20, **options}


sales = read("monthly_sales")
states = read("delivery_by_state")
states.insert(0, "state", states["state_code"].map(STATES))
delays = read("score_by_delay")

late_rate = states["late_order_count"].sum() / states["delivered_order_count"].sum()
total_score = delays["average_score"] * delays["review_count"]
score = total_score.groupby(delays["is_late"]).sum() / (
    delays.groupby("is_late")["review_count"].sum()
)

st.title("Late parcels get two stars less")
st.write(
    "Orders of Olist, a Brazilian marketplace, from September 2016 to October 2018, without the "
    "cancelled ones."
)

tiles = st.columns(4)
tiles[0].metric("Orders sold", f"{sales['order_count'].sum():,}")
tiles[1].metric("Products sold", f"R$ {sales['items_amount'].sum() / 1e6:.1f}M")
tiles[2].metric("Delivered late", f"{late_rate:.1%}")
tiles[3].metric(
    "Score when late",
    f"{score[True]:.2f} / 5",
    f"{score[False]:.2f} on time",
    delta_color="off",
    delta_arrow="off",
)

st.subheader("The score drops from the first late days")
st.caption("Average review score, by day of delivery compared with the promised day.")
delay_order = delays["delay_label"].tolist()
base = alt.Chart(delays).encode(
    x=alt.X("delay_label:N", sort=delay_order, title=None, axis=alt.Axis(labelAngle=0)),
    y=alt.Y(
        "average_score:Q", title=None, scale=alt.Scale(domain=[0, 5]), axis=alt.Axis(tickCount=5)
    ),
    tooltip=[
        alt.Tooltip("delay_label:N", title="Delivery"),
        alt.Tooltip("average_score:Q", title="Average score", format=".2f"),
        alt.Tooltip("order_count:Q", title="Orders", format=","),
    ],
)
show(
    base.mark_bar(**bars(size=24)).encode(
        color=alt.condition("datum.is_late", alt.value(INK), alt.value(MUTED))
    )
    + base.mark_text(dy=-9, color=TEXT, fontSize=12).encode(
        text=alt.Text("average_score:Q", format=".1f")
    ),
    height=280,
)
st.caption("Black: late. Grey: on time." if not DARK else "White: late. Grey: on time.")

st.subheader("The late rate varies fourfold between states")
large = states[states["delivered_order_count"] >= SMALLEST_STATE]
st.caption(
    f"Share of late orders, in the {len(large)} states with at least {SMALLEST_STATE} delivered "
    "orders. The table below has all 27."
)
tooltip = [
    alt.Tooltip("state:N", title="State"),
    alt.Tooltip("late_rate:Q", title="Late", format=".1%"),
    alt.Tooltip("delivered_order_count:Q", title="Delivered orders", format=","),
    alt.Tooltip("average_days_to_deliver:Q", title="Average days", format=".1f"),
]
base = alt.Chart(large).encode(
    x=alt.X("late_rate:Q", title=None, axis=alt.Axis(format=".0%", tickCount=5)),
    y=alt.Y("state:N", sort="-x", title=None),
    tooltip=tooltip,
)
average = pd.DataFrame({"rate": [late_rate], "label": [f"All states {late_rate:.1%}"]})
rule = alt.Chart(average).encode(x="rate:Q")
show(
    base.mark_bar(**bars(size=12, color=INK))
    + rule.mark_rule(color=TEXT, strokeDash=[6, 4], strokeWidth=1.5)
    + rule.mark_text(align="left", dx=6, color=TEXT, fontSize=12, y="height", dy=-8).encode(
        text="label:N"
    ),
    height=420,
)

st.subheader("Sales grew sixfold in 2017, then levelled off")
st.caption(
    "Products sold by month of purchase, in thousands of reais. The months before January 2017 and "
    "after August 2018 have almost no data: they are only in the tables."
)
full = sales[sales["month_start"].between(FIRST_FULL_MONTH, LAST_FULL_MONTH)].copy()
full["thousands"] = full["items_amount"] / 1000
full["month"] = pd.to_datetime(full["month_start"]).dt.strftime("%b %Y")
quarters = full["month"].tolist()[::3]
base = alt.Chart(full).encode(
    x=alt.X(
        "month:N",
        sort=full["month"].tolist(),
        title=None,
        axis=alt.Axis(values=quarters, labelAngle=0),
    ),
    y=alt.Y("thousands:Q", title=None, axis=alt.Axis(format=",.0f", tickCount=5)),
    tooltip=[
        alt.Tooltip("month:N", title="Month"),
        alt.Tooltip("items_amount:Q", title="Products sold (R$)", format=",.0f"),
        alt.Tooltip("order_count:Q", title="Orders", format=","),
        alt.Tooltip("average_basket:Q", title="Average basket (R$)", format=".2f"),
    ],
)
peak = base.transform_filter(alt.datum.thousands == full["thousands"].max())
show(
    base.mark_bar(**bars(size=18, color=INK))
    + peak.mark_text(dy=-9, color=TEXT, fontSize=12).encode(
        text=alt.Text("thousands:Q", format=",.0f")
    ),
    height=280,
)

with st.expander("Tables"):
    for title, table in (("By delay", delays), ("By state", states), ("By month", sales)):
        st.write(title)
        st.dataframe(table, hide_index=True)

st.caption(
    "Data: [Brazilian E-Commerce Public Dataset by Olist]"
    "(https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0. "
    "Totals computed with dbt on Snowflake."
)
