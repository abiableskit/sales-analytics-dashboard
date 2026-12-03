"""Interactive sales analytics dashboard. Run with: streamlit run app.py

This file only handles the page: filters, layout and charts. All the maths lives in dashboard/metrics.py.
"""
import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard import metrics as m
from dashboard import warehouse
from dashboard.data import generate

st.set_page_config(page_title="Sales Analytics", page_icon=":material/bar_chart:", layout="wide")

SOURCE_WAREHOUSE = "Data warehouse (pipeline)"
SOURCE_DEMO = "Built-in demo data"
SOURCE_UPLOAD = "Upload a CSV"


@st.cache_data
def load_warehouse() -> pd.DataFrame:
    return warehouse.load()


@st.cache_data
def load_demo() -> pd.DataFrame:
    return generate()


@st.cache_data
def load_upload(uploaded) -> pd.DataFrame:
    df = pd.read_csv(uploaded, parse_dates=["date"])
    required = {"order_id", "date", "region", "channel", "customer_id", "product",
                "category", "units", "revenue", "profit"}
    # I check an uploaded file has every column I need and say exactly what's missing, instead of crashing later.
    missing = required - set(df.columns)
    if missing:
        st.error(f"Uploaded file is missing columns: {', '.join(sorted(missing))}")
        st.stop()
    return df


# ---------- Sidebar ----------
st.sidebar.title(":material/tune: Filters")
# I only offer the warehouse when the pipeline's database is on this machine; online the app uses demo data.
sources = ([SOURCE_WAREHOUSE] if warehouse.available() else []) + [SOURCE_DEMO, SOURCE_UPLOAD]
source = st.sidebar.radio("Data source", sources)
if source == SOURCE_WAREHOUSE:
    df = load_warehouse()
    st.sidebar.caption(f"Reading `marts.sales_orders` from `{warehouse.WAREHOUSE_PATH.name}`")
elif source == SOURCE_UPLOAD:
    uploaded = st.sidebar.file_uploader("Orders CSV", type="csv")
    if uploaded is None:
        st.info("Upload a CSV with the columns listed in the README, or pick another data source.")
        st.stop()
    df = load_upload(uploaded)
else:
    df = load_demo()

min_d, max_d = df["date"].min().date(), df["date"].max().date()
# Default to the latest calendar year so the previous year is available for comparison
default_start = max(min_d, max_d.replace(month=1, day=1))
date_range = st.sidebar.date_input("Date range", (default_start, max_d), min_d, max_d)
if not isinstance(date_range, tuple) or len(date_range) != 2:
    st.info("Pick a start and end date.")
    st.stop()
start, end = (pd.Timestamp(d) for d in date_range)


def multiselect(label, col):
    options = sorted(df[col].unique())
    return st.sidebar.multiselect(label, options, default=options)


regions = multiselect("Region", "region")
categories = multiselect("Category", "category")
channels = multiselect("Channel", "channel")

mask = df["region"].isin(regions) & df["category"].isin(categories) & df["channel"].isin(channels)
scoped = df[mask]
current = scoped[(scoped["date"] >= start) & (scoped["date"] <= end)]
previous = m.previous_period(scoped, start, end)

st.title("Sales Analytics Dashboard")
st.caption(f"{start:%d %b %Y} – {end:%d %b %Y} · compared with the previous period of equal length")

if current.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ---------- KPIs ----------
cur, prev = m.kpis(current), m.kpis(previous)


def delta(a, b):
    d = m.pct_change(a, b)
    return None if d is None else f"{d:+.1%}"


cols = st.columns(5)
cols[0].metric("Revenue", m.money(cur.revenue), delta(cur.revenue, prev.revenue))
cols[1].metric("Profit", m.money(cur.profit), delta(cur.profit, prev.profit))
cols[2].metric("Orders", f"{cur.orders:,}", delta(cur.orders, prev.orders))
cols[3].metric("Avg order value", m.money(cur.avg_order_value, 2), delta(cur.avg_order_value, prev.avg_order_value))
cols[4].metric("Profit margin", f"{cur.margin:.1%}", delta(cur.margin, prev.margin))

# ---------- Trend ----------
trend = m.monthly_trend(current)
fig = px.bar(trend, x="date", y="revenue", labels={"date": "", "revenue": f"Revenue ({m.CURRENCY})"})
fig.update_yaxes(tickprefix=m.CURRENCY)
fig.add_scatter(x=trend["date"], y=trend["revenue_3m_avg"], mode="lines", name="3-month average")
fig.update_layout(title="Monthly revenue", legend=dict(orientation="h", y=1.1), height=380)
st.plotly_chart(fig, width="stretch")

# ---------- Breakdowns ----------
left, right = st.columns(2)
with left:
    top = m.top_n(current, "product", 8).sort_values("revenue")
    st.plotly_chart(
        px.bar(top, x="revenue", y="product", orientation="h", color="margin",
               color_continuous_scale="Blues", title="Top products by revenue (colour = margin)",
               labels={"revenue": f"Revenue ({m.CURRENCY})", "product": ""})
        .update_layout(height=380).update_xaxes(tickprefix=m.CURRENCY, nticks=4),
        width="stretch",
    )
with right:
    cat = m.breakdown(current, "category")
    st.plotly_chart(
        px.pie(cat, names="category", values="revenue", hole=0.5, title="Revenue share by category")
        .update_layout(height=380),
        width="stretch",
    )

left, right = st.columns(2)
with left:
    reg = m.breakdown(current, "region")
    st.plotly_chart(
        px.bar(reg, x="region", y=["revenue", "profit"], barmode="group", title="Region performance",
               labels={"value": f"Pula ({m.CURRENCY})", "region": "", "variable": ""})
        .update_layout(height=360).update_yaxes(tickprefix=m.CURRENCY),
        width="stretch",
    )
with right:
    heat = m.weekday_heatmap(current)
    st.plotly_chart(
        px.imshow(heat, color_continuous_scale="Blues", aspect="auto",
                  title="Average daily revenue by weekday and month",
                  labels={"color": f"{m.CURRENCY}/day"}).update_layout(height=360),
        width="stretch",
    )

# ---------- Insights ----------
st.subheader("Key insights")
best_region = reg.iloc[0]
best_product = m.top_n(current, "product", 1).iloc[0]
growth = m.pct_change(cur.revenue, prev.revenue)
st.markdown(
    f"- **{best_region['region']}** is the strongest region with **{best_region['share']:.0%}** of revenue.\n"
    f"- **{best_product['product']}** is the top product at **{m.money(best_product['revenue'])}**.\n"
    + (f"- Revenue is **{'up' if growth >= 0 else 'down'} {abs(growth):.1%}** on the previous period.\n"
       if growth is not None else "")
    + f"- **{m.repeat_customer_rate(current):.0%}** of customers ordered more than once."
)

with st.expander("View and download the filtered data"):
    st.dataframe(current.sort_values("date", ascending=False), width="stretch", height=300)
    st.download_button("Download CSV", current.to_csv(index=False), "filtered_orders.csv", "text/csv")
