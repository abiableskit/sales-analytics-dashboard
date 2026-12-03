"""Synthetic e-commerce orders with seasonality, growth and regional mix."""
import numpy as np
import pandas as pd

PRODUCTS = {
    # product: (category, unit_price, unit_cost)
    "Wireless Earbuds": ("Electronics", 79.0, 38.0),
    "Smart Watch": ("Electronics", 199.0, 110.0),
    "Laptop Stand": ("Electronics", 45.0, 18.0),
    "Running Shoes": ("Apparel", 120.0, 55.0),
    "Rain Jacket": ("Apparel", 95.0, 40.0),
    "Yoga Mat": ("Sports", 35.0, 12.0),
    "Dumbbell Set": ("Sports", 150.0, 85.0),
    "Coffee Grinder": ("Home", 65.0, 28.0),
    "Desk Lamp": ("Home", 40.0, 15.0),
    "Water Bottle": ("Sports", 25.0, 7.0),
}
REGIONS = {"North": 0.30, "South": 0.20, "East": 0.28, "West": 0.22}
CHANNELS = {"Website": 0.55, "Mobile App": 0.30, "Marketplace": 0.15}


def generate(start: str = "2024-01-01", end: str = "2025-12-31", seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    days = pd.date_range(start, end, freq="D")
    t = np.arange(len(days))
    # 25% yearly growth, Q4 peak, weekend bump
    # A bump centred on early December, for the holiday peak.
    seasonal = 1 + 0.35 * np.exp(-((days.day_of_year - 335) ** 2) / (2 * 25**2))
    weekend = np.where(days.day_of_week >= 5, 1.2, 1.0)
    daily_orders = rng.poisson(40 * (1.25 ** (t / 365)) * seasonal * weekend)

    dates = np.repeat(days.values, daily_orders)
    n = len(dates)
    names = list(PRODUCTS)
    product = rng.choice(names, n, p=np.array([14, 6, 10, 11, 7, 12, 4, 9, 11, 16]) / 100)
    cat, price, cost = (np.array([PRODUCTS[p][i] for p in product]) for i in range(3))
    price = price.astype(float)
    discount = rng.choice([0, 0.1, 0.2], n, p=[0.75, 0.18, 0.07])
    units = rng.choice([1, 2, 3, 4], n, p=[0.68, 0.2, 0.08, 0.04])
    revenue = (units * price * (1 - discount)).round(2)

    return pd.DataFrame({
        "order_id": np.arange(100000, 100000 + n),
        "date": pd.to_datetime(dates),
        "region": rng.choice(list(REGIONS), n, p=list(REGIONS.values())),
        "channel": rng.choice(list(CHANNELS), n, p=list(CHANNELS.values())),
        "customer_id": rng.integers(1, int(n * 0.35), n),
        "product": product,
        "category": cat,
        "units": units,
        "discount": discount,
        "revenue": revenue,
        "profit": (revenue - units * cost.astype(float)).round(2),
    })
