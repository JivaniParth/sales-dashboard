# Sales & Revenue Analysis Dashboard (Streamlit)

An interactive dashboard for analyzing sales and revenue data, built with Streamlit + Plotly.

## Data

Bundled at `data/superstore.csv` — the well-known "Sample Superstore" dataset
(US retail orders, Jan 2015 – Dec 2018; 9,994 orders across Furniture,
Office Supplies, and Technology). It's the standard public dataset used widely
for BI/analytics training (originally distributed as Tableau's Sample-Superstore).

You can also upload your own Excel/CSV file from the sidebar — it should ideally
contain columns like `Order Date`, `Sales`, `Category`, `Region`, etc. Missing
columns are handled gracefully (related charts are simply skipped).

## Features

- **Import** data from CSV/Excel (bundled sample, or upload your own)
- **KPIs**: total sales, total orders, avg order value, total profit, profit margin
- **Revenue trend** chart (monthly/quarterly/yearly, with profit overlay)
- **Sales by Category** and **Sales by Region**
- **Top-performing products** (adjustable top-N)
- **Sub-category** sales vs. profit
- **Sales by U.S. state** choropleth map
- **Filters/slicers**: date range, region, category, sub-category, segment
- Filtered data table + CSV export

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL Streamlit prints (usually http://localhost:8501).

## Project structure

```
sales_dashboard/
├── app.py               # Streamlit app
├── requirements.txt
├── data/
│   └── superstore.csv   # Sample dataset
└── README.md
```
