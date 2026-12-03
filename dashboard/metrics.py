"""Pure, testable analytics functions used by the dashboard.

I kept every calculation here, away from the Streamlit code, so I can test the numbers on small tables where
I know the right answer. A wrong number is worse than an ugly chart."""
from dataclasses import dataclass
from typing import Optional

import pandas as pd

CURRENCY = "P"  # Botswana pula (BWP)


def money(value: float, decimals: int = 0) -> str:
    """Format an amount in pula the way it is written in Botswana: P1,234 or -P12.50."""
    sign = "-" if value < 0 else ""
    return f"{sign}{CURRENCY}{abs(value):,.{decimals}f}"


@dataclass
class KPIs:
    revenue: float
    profit: float
    orders: int
    customers: int
    avg_order_value: float
    margin: float


def kpis(df: pd.DataFrame) -> KPIs:
    revenue = float(df["revenue"].sum())
    orders = int(df["order_id"].nunique())
    return KPIs(
        revenue=revenue,
        profit=float(df["profit"].sum()),
        orders=orders,
        customers=int(df["customer_id"].nunique()),
        # I guard every division so an empty filter shows 0 instead of crashing.
        avg_order_value=revenue / orders if orders else 0.0,
        margin=float(df["profit"].sum()) / revenue if revenue else 0.0,
    )


def pct_change(current: float, previous: float) -> Optional[float]:
    """Percent change, or None when there is no meaningful baseline."""
    # No sales in the previous period means there's nothing to compare with, so I show no change rather than 'infinite %'.
    if not previous:
        return None
    return (current - previous) / abs(previous)


def previous_period(df: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Rows in the equally long window immediately before [start, end]."""
    # Same length as the selected window, so 30 days are always compared with the 30 days before.
    length = end - start + pd.Timedelta(days=1)
    return df[(df["date"] >= start - length) & (df["date"] < start)]


def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    out = (
        df.set_index("date")
        .resample("MS")
        .agg(revenue=("revenue", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique"))
        .reset_index()
    )
    # A 3-month moving average smooths one-off spikes so the real trend is visible.
    out["revenue_3m_avg"] = out["revenue"].rolling(3, min_periods=1).mean()
    return out


def breakdown(df: pd.DataFrame, by: str) -> pd.DataFrame:
    out = (
        df.groupby(by, as_index=False)
        .agg(revenue=("revenue", "sum"), profit=("profit", "sum"), units=("units", "sum"))
        .sort_values("revenue", ascending=False)
    )
    total = out["revenue"].sum()
    out["share"] = out["revenue"] / total if total else 0.0
    # Margin is left blank where revenue is zero, instead of dividing by zero.
    out["margin"] = out["profit"] / out["revenue"].where(out["revenue"] != 0)
    return out.reset_index(drop=True)


def top_n(df: pd.DataFrame, by: str = "product", n: int = 5) -> pd.DataFrame:
    return breakdown(df, by).head(n)


def weekday_heatmap(df: pd.DataFrame) -> pd.DataFrame:
    """Average revenue per (month, weekday) for a seasonality heatmap."""
    days = df.groupby(df["date"].dt.normalize())["revenue"].sum().reset_index()
    days["weekday"] = days["date"].dt.day_name().str[:3]
    days["month"] = days["date"].dt.month_name().str[:3]
    order_w = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    order_m = [m[:3] for m in pd.date_range("2000-01-01", periods=12, freq="MS").month_name()]
    pivot = days.pivot_table(index="weekday", columns="month", values="revenue", aggfunc="mean")
    return pivot.reindex(index=order_w, columns=[m for m in order_m if m in pivot.columns])


def repeat_customer_rate(df: pd.DataFrame) -> float:
    counts = df.groupby("customer_id")["order_id"].nunique()
    return float((counts > 1).mean()) if len(counts) else 0.0
