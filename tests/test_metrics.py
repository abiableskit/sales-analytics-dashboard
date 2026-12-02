import pandas as pd
import pytest

from dashboard import metrics as m
from dashboard.data import generate


@pytest.fixture
def small():
    return pd.DataFrame({
        "order_id": [1, 2, 3, 4],
        "date": pd.to_datetime(["2025-01-01", "2025-01-15", "2025-02-01", "2025-02-03"]),
        "customer_id": [10, 10, 20, 30],
        "product": ["A", "B", "A", "C"],
        "category": ["X", "X", "X", "Y"],
        "region": ["N", "S", "N", "N"],
        "units": [1, 2, 1, 1],
        "revenue": [100.0, 50.0, 100.0, 50.0],
        "profit": [40.0, 10.0, 40.0, 10.0],
    })


def test_kpis(small):
    k = m.kpis(small)
    assert k.revenue == 300 and k.profit == 100
    assert k.orders == 4 and k.customers == 3
    assert k.avg_order_value == 75
    assert k.margin == pytest.approx(1 / 3)


def test_kpis_empty(small):
    k = m.kpis(small.iloc[0:0])
    assert k.avg_order_value == 0 and k.margin == 0


@pytest.mark.parametrize("cur,prev,exp", [(110, 100, 0.10), (90, 100, -0.10), (5, 0, None)])
def test_pct_change(cur, prev, exp):
    assert m.pct_change(cur, prev) == (pytest.approx(exp) if exp is not None else None)


def test_previous_period(small):
    prev = m.previous_period(small, pd.Timestamp("2025-02-01"), pd.Timestamp("2025-02-28"))
    # 28-day window before Feb 1 -> Jan 4..Jan 31
    assert list(prev["order_id"]) == [2]


def test_monthly_trend(small):
    t = m.monthly_trend(small)
    assert list(t["revenue"]) == [150, 150]
    assert list(t["orders"]) == [2, 2]


def test_breakdown_shares_sum_to_one(small):
    b = m.breakdown(small, "product")
    assert b.iloc[0]["product"] == "A"
    assert b["share"].sum() == pytest.approx(1)
    assert b.iloc[0]["margin"] == pytest.approx(0.4)


def test_repeat_customer_rate(small):
    assert m.repeat_customer_rate(small) == pytest.approx(1 / 3)


def test_generated_data_has_growth_and_q4_peak():
    df = generate(seed=1)
    yearly = df.groupby(df["date"].dt.year)["revenue"].sum()
    assert yearly[2025] > yearly[2024] * 1.1
    monthly = df[df["date"].dt.year == 2024].groupby(df["date"].dt.month)["revenue"].sum()
    assert monthly.idxmax() in (11, 12)
    assert (df["revenue"] > 0).all()


def test_weekday_heatmap_shape():
    h = m.weekday_heatmap(generate("2025-01-01", "2025-12-31"))
    assert h.shape == (7, 12)
    assert h.loc["Sat"].mean() > h.loc["Tue"].mean()


def test_warehouse_loader(tmp_path):
    import duckdb

    from dashboard import warehouse

    path = tmp_path / "wh.duckdb"
    con = duckdb.connect(str(path))
    con.execute("create schema marts")
    con.execute("""
        create table marts.sales_orders as select
            'ORD-1' order_id, date '2025-01-02' date, 'North' region, 'Website' channel,
            7 customer_id, 'Yoga Mat' product, 'Sports' category, 2 units,
            0.1::decimal(4,2) discount, 63.00::decimal(10,2) revenue, 39.00::decimal(10,2) profit
    """)
    con.close()

    assert warehouse.available(path)
    df = warehouse.load(path)
    assert str(df["date"].dtype).startswith("datetime64")
    assert m.kpis(df).revenue == 63.0


def test_money_formats_pula():
    assert m.money(1234.4) == "P1,234"
    assert m.money(12.5, 2) == "P12.50"
    assert m.money(-12.5, 2) == "-P12.50"
