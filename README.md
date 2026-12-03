# 📊 Sales Analytics Dashboard

**▶ Live demo: [abia-sales-analytics-dashboard.streamlit.app](https://abia-sales-analytics-dashboard.streamlit.app)**

An interactive business-intelligence dashboard built with **Streamlit**, **pandas** and **Plotly**. It turns order data into KPIs, trends and plain-English insights.

It is the **serving layer** of the [Retail Data Pipeline](https://github.com/abiableskit/retail-data-pipeline): it reads the dbt-built `marts.sales_orders` table straight from the DuckDB warehouse. It can also run on built-in demo data or **a CSV you upload**, so the live demo works without the pipeline.

```
source files → ingest → raw → dbt staging → dbt marts → 📊 this dashboard
```

![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B) ![pandas](https://img.shields.io/badge/pandas-analysis-150458)

## Features
- **KPI cards**: revenue, profit, orders, average order value and margin, each with a **period-over-period change** against the previous window of the same length
- **Interactive filters**: date range, region, product category and sales channel
- **Charts**: monthly revenue with a 3-month moving average, top products colored by margin, category share, region revenue vs profit, and a weekday-by-month seasonality heatmap
- **Automatic insights**: the best region, the top product, growth direction and the repeat-customer rate, written as plain sentences
- **Three data sources**: the pipeline's DuckDB warehouse (picked automatically when it exists), demo data, or an uploaded CSV
- **Bring your own data**: upload a CSV with the same columns; it is checked for missing columns with a clear error message
- **Export**: download the filtered data as a CSV
- **Tested analytics layer**: every calculation lives in `dashboard/metrics.py` as a pure function with unit tests, kept apart from the UI

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
streamlit run app.py        # → http://localhost:8501
```

### Live demo
**https://abia-sales-analytics-dashboard.streamlit.app**: deployed on Streamlit Community Cloud, where it runs on the built-in demo data. Free hosting: if it has been idle, it takes about 30 seconds to wake up.

## Data
**From the pipeline:** clone the [Retail Data Pipeline](https://github.com/abiableskit/retail-data-pipeline) into a folder next to this one and run `make run` there. The dashboard then finds `../retail-data-pipeline/data/warehouse.duckdb` on its own; set `WAREHOUSE_PATH` to use another location.

**Demo data:** `dashboard/data.py` generates about 40,000 realistic orders across 2024–2025. The data includes 25% annual growth, a Q4 holiday peak, weekend uplift, discounts and per-product margins, so the dashboard has real patterns to find.

CSV columns for your own data: `order_id, date, region, channel, customer_id, product, category, units, revenue, profit`

## Project structure
```
app.py                 # Streamlit UI
dashboard/metrics.py   # KPI, trend, breakdown and seasonality functions (unit tested)
dashboard/warehouse.py # reads marts.sales_orders from the DuckDB warehouse
dashboard/data.py      # synthetic demo data generator
tests/test_metrics.py
```

## Tests
```bash
pytest -v
```
