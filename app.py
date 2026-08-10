import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# ----------------------------------------------------------------------------
# Page config
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Sales & Revenue Analysis Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_PATH = Path(__file__).parent / "data" / "superstore.csv"


# ----------------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------------
@st.cache_data
def load_data(uploaded_file=None):
    """Load sales data either from an uploaded file or the bundled sample dataset."""
    if uploaded_file is not None:
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
    else:
        df = pd.read_csv(DATA_PATH)

    # Normalize column names (strip whitespace)
    df.columns = [c.strip() for c in df.columns]

    # Parse dates
    for col in ["Order Date", "Ship Date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # Ensure numeric columns are numeric
    for col in ["Sales", "Profit", "Quantity", "Discount"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["Order Date", "Sales"])
    return df


# ----------------------------------------------------------------------------
# Sidebar - data source & filters
# ----------------------------------------------------------------------------
st.sidebar.title("📊 Sales Dashboard")
st.sidebar.caption("Sample Superstore dataset (US retail orders, 2015–2018)")

st.sidebar.markdown("### Data source")
uploaded_file = st.sidebar.file_uploader(
    "Upload your own Excel/CSV (optional)", type=["csv", "xlsx", "xls"]
)

df_raw = load_data(uploaded_file)

st.sidebar.markdown("### Filters")

# Date range filter
min_date, max_date = df_raw["Order Date"].min(), df_raw["Order Date"].max()
date_range = st.sidebar.date_input(
    "Order date range",
    value=(min_date.date(), max_date.date()),
    min_value=min_date.date(),
    max_value=max_date.date(),
)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date.date(), max_date.date()

# Region filter
regions = sorted(df_raw["Region"].dropna().unique().tolist()) if "Region" in df_raw else []
sel_regions = st.sidebar.multiselect("Region", regions, default=regions)

# Category filter
categories = sorted(df_raw["Category"].dropna().unique().tolist()) if "Category" in df_raw else []
sel_categories = st.sidebar.multiselect("Category", categories, default=categories)

# Sub-category filter (dependent on category)
if "Sub-Category" in df_raw:
    sub_pool = df_raw[df_raw["Category"].isin(sel_categories)] if sel_categories else df_raw
    sub_categories = sorted(sub_pool["Sub-Category"].dropna().unique().tolist())
else:
    sub_categories = []
sel_subcats = st.sidebar.multiselect("Sub-Category", sub_categories, default=sub_categories)

# Segment filter
segments = sorted(df_raw["Segment"].dropna().unique().tolist()) if "Segment" in df_raw else []
sel_segments = st.sidebar.multiselect("Customer Segment", segments, default=segments)

# ----------------------------------------------------------------------------
# Apply filters
# ----------------------------------------------------------------------------
mask = (
    (df_raw["Order Date"].dt.date >= start_date)
    & (df_raw["Order Date"].dt.date <= end_date)
)
if sel_regions:
    mask &= df_raw["Region"].isin(sel_regions)
if sel_categories:
    mask &= df_raw["Category"].isin(sel_categories)
if sel_subcats:
    mask &= df_raw["Sub-Category"].isin(sel_subcats)
if sel_segments:
    mask &= df_raw["Segment"].isin(sel_segments)

df = df_raw[mask].copy()

st.sidebar.markdown("---")
st.sidebar.caption(f"{len(df):,} of {len(df_raw):,} orders match current filters")

# ----------------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------------
st.title("Sales & Revenue Analysis Dashboard")
st.caption(
    "Import data from Excel/CSV, track KPIs, and explore sales & revenue trends interactively."
)

if df.empty:
    st.warning("No data matches the selected filters. Adjust the filters in the sidebar.")
    st.stop()

# ----------------------------------------------------------------------------
# KPI Row
# ----------------------------------------------------------------------------
has_profit = "Profit" in df.columns

total_sales = df["Sales"].sum()
total_orders = df["Order ID"].nunique() if "Order ID" in df.columns else len(df)
avg_order_value = total_sales / total_orders if total_orders else 0
total_profit = df["Profit"].sum() if has_profit else None
profit_margin = (total_profit / total_sales * 100) if has_profit and total_sales else None
total_qty = df["Quantity"].sum() if "Quantity" in df.columns else None

kpi_cols = st.columns(5 if has_profit else 3)

kpi_cols[0].metric("Total Sales", f"${total_sales:,.0f}")
kpi_cols[1].metric("Total Orders", f"{total_orders:,}")
kpi_cols[2].metric("Avg Order Value", f"${avg_order_value:,.2f}")
if has_profit:
    kpi_cols[3].metric("Total Profit", f"${total_profit:,.0f}")
    kpi_cols[4].metric("Profit Margin", f"{profit_margin:,.1f}%")

st.markdown("---")

# ----------------------------------------------------------------------------
# Revenue trend
# ----------------------------------------------------------------------------
trend_col, gran_col = st.columns([5, 1])
with gran_col:
    granularity = st.selectbox("Trend by", ["Month", "Quarter", "Year"], index=0)

freq_map = {"Month": "MS", "Quarter": "QS", "Year": "YS"}
trend = (
    df.set_index("Order Date")
    .resample(freq_map[granularity])
    .agg(Sales=("Sales", "sum"), **({"Profit": ("Profit", "sum")} if has_profit else {}))
    .reset_index()
)

fig_trend = go.Figure()
fig_trend.add_trace(
    go.Scatter(
        x=trend["Order Date"], y=trend["Sales"], name="Sales", mode="lines+markers",
        line=dict(color="#4C6EF5", width=3), fill="tozeroy", fillcolor="rgba(76,110,245,0.1)"
    )
)
if has_profit:
    fig_trend.add_trace(
        go.Scatter(
            x=trend["Order Date"], y=trend["Profit"], name="Profit", mode="lines+markers",
            line=dict(color="#2F9E44", width=2, dash="dot"), yaxis="y2"
        )
    )
    fig_trend.update_layout(
        yaxis2=dict(title="Profit ($)", overlaying="y", side="right", showgrid=False)
    )

fig_trend.update_layout(
    title=f"Revenue Trend by {granularity}",
    xaxis_title="",
    yaxis_title="Sales ($)",
    hovermode="x unified",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(t=60, l=10, r=10, b=10),
    height=400,
)
with trend_col:
    pass
st.plotly_chart(fig_trend, use_container_width=True)

# ----------------------------------------------------------------------------
# Category / Region breakdown
# ----------------------------------------------------------------------------
c1, c2 = st.columns(2)

with c1:
    if "Category" in df.columns:
        cat_sales = df.groupby("Category", as_index=False)["Sales"].sum().sort_values("Sales", ascending=False)
        fig_cat = px.bar(
            cat_sales, x="Sales", y="Category", orientation="h",
            title="Sales by Category", color="Sales", color_continuous_scale="Blues",
            text_auto=".2s",
        )
        fig_cat.update_layout(showlegend=False, coloraxis_showscale=False, margin=dict(t=60, l=10, r=10, b=10), height=350)
        st.plotly_chart(fig_cat, use_container_width=True)

with c2:
    if "Region" in df.columns:
        reg_sales = df.groupby("Region", as_index=False)["Sales"].sum().sort_values("Sales", ascending=False)
        fig_reg = px.pie(
            reg_sales, names="Region", values="Sales", title="Sales by Region", hole=0.45,
            color_discrete_sequence=px.colors.sequential.Blues_r,
        )
        fig_reg.update_layout(margin=dict(t=60, l=10, r=10, b=10), height=350)
        st.plotly_chart(fig_reg, use_container_width=True)

# ----------------------------------------------------------------------------
# Top products & sub-category performance
# ----------------------------------------------------------------------------
c3, c4 = st.columns(2)

with c3:
    if "Product Name" in df.columns:
        top_n = st.slider("Top-performing products (by sales)", 5, 20, 10)
        top_products = (
            df.groupby("Product Name", as_index=False)["Sales"]
            .sum()
            .sort_values("Sales", ascending=False)
            .head(top_n)
        )
        fig_top = px.bar(
            top_products.sort_values("Sales"), x="Sales", y="Product Name", orientation="h",
            title=f"Top {top_n} Products by Sales", color="Sales", color_continuous_scale="Tealgrn",
        )
        fig_top.update_layout(showlegend=False, coloraxis_showscale=False, margin=dict(t=60, l=10, r=10, b=10), height=450)
        st.plotly_chart(fig_top, use_container_width=True)

with c4:
    if "Sub-Category" in df.columns:
        subcat = df.groupby("Sub-Category", as_index=False).agg(
            Sales=("Sales", "sum"), **({"Profit": ("Profit", "sum")} if has_profit else {})
        )
        if has_profit:
            fig_sub = px.scatter(
                subcat, x="Sales", y="Profit", text="Sub-Category", size="Sales",
                color="Profit", color_continuous_scale="RdYlGn",
                title="Sub-Category: Sales vs Profit",
            )
            fig_sub.update_traces(textposition="top center")
        else:
            fig_sub = px.bar(subcat.sort_values("Sales"), x="Sales", y="Sub-Category", orientation="h",
                              title="Sales by Sub-Category")
        fig_sub.update_layout(margin=dict(t=60, l=10, r=10, b=10), height=450)
        st.plotly_chart(fig_sub, use_container_width=True)

# ----------------------------------------------------------------------------
# State-level map
# ----------------------------------------------------------------------------
if {"State", "Country"}.issubset(df.columns):
    st.markdown("### Sales by State")
    us_state_abbrev = {
        'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR', 'California': 'CA',
        'Colorado': 'CO', 'Connecticut': 'CT', 'Delaware': 'DE', 'District of Columbia': 'DC',
        'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI', 'Idaho': 'ID', 'Illinois': 'IL',
        'Indiana': 'IN', 'Iowa': 'IA', 'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA',
        'Maine': 'ME', 'Maryland': 'MD', 'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN',
        'Mississippi': 'MS', 'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV',
        'New Hampshire': 'NH', 'New Jersey': 'NJ', 'New Mexico': 'NM', 'New York': 'NY',
        'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH', 'Oklahoma': 'OK', 'Oregon': 'OR',
        'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC', 'South Dakota': 'SD',
        'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT', 'Vermont': 'VT', 'Virginia': 'VA',
        'Washington': 'WA', 'West Virginia': 'WV', 'Wisconsin': 'WI', 'Wyoming': 'WY',
    }
    state_sales = df.groupby("State", as_index=False)["Sales"].sum()
    state_sales["code"] = state_sales["State"].map(us_state_abbrev)
    state_sales = state_sales.dropna(subset=["code"])
    if not state_sales.empty:
        fig_map = px.choropleth(
            state_sales, locations="code", locationmode="USA-states", color="Sales",
            scope="usa", color_continuous_scale="Blues", hover_name="State",
        )
        fig_map.update_layout(margin=dict(t=10, l=10, r=10, b=10), height=450)
        st.plotly_chart(fig_map, use_container_width=True)

# ----------------------------------------------------------------------------
# Raw data explorer
# ----------------------------------------------------------------------------
st.markdown("### Order-level Data")
st.dataframe(df.sort_values("Order Date", ascending=False), use_container_width=True, height=350)

csv_bytes = df.to_csv(index=False).encode("utf-8")
st.download_button("Download filtered data as CSV", csv_bytes, "filtered_sales_data.csv", "text/csv")

st.caption(
    "Data source: Sample Superstore dataset (public sample retail dataset widely used for "
    "BI/analytics training, e.g. Tableau's Sample-Superstore)."
)
