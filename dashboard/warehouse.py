"""Read the `marts.sales_orders` table built by the Retail Data Pipeline (dbt + DuckDB)."""
import os
from pathlib import Path

import duckdb
import pandas as pd

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "retail-data-pipeline" / "data" / "warehouse.duckdb"
WAREHOUSE_PATH = Path(os.getenv("WAREHOUSE_PATH", DEFAULT_PATH))

QUERY = """
select order_id, date, region, channel, customer_id, product, category,
       units, discount, revenue, profit
from marts.sales_orders
"""


def available(path: Path = WAREHOUSE_PATH) -> bool:
    return path.exists()


def load(path: Path = WAREHOUSE_PATH) -> pd.DataFrame:
    con = duckdb.connect(str(path), read_only=True)
    try:
        df = con.execute(QUERY).df()
    finally:
        con.close()
    df["date"] = pd.to_datetime(df["date"])
    for col in ("discount", "revenue", "profit"):
        df[col] = df[col].astype(float)
    return df
