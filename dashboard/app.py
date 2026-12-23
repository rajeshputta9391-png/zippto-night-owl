
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)
st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

[data-testid="stMetric"] {
    background-color: #111E32;
    border: 1px solid #26364C;
    padding: 20px;
    border-radius: 14px;
}

[data-testid="stMetric"]:hover {
    border-color: #38BDF8;
}

[data-testid="stMetricValue"] {
    font-size: 28px;
    font-weight: 700;
}

[data-testid="stMetricLabel"] {
    color: #94A3B8;
}

[data-testid="stSidebar"] {
    border-right: 1px solid #26364C;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 15px;
}

.stTabs [data-baseweb="tab"] {
    font-weight: 600;
    padding: 12px;
}

</style>
""", unsafe_allow_html=True)
ROOT = Path(__file__).resolve().parent.parent

# Load processed data
@st.cache_data
def load_data():
    return pd.read_csv(
        ROOT / "data/processed/order_economics.csv"
    )

try:
    df = load_data()
except FileNotFoundError:
    st.error("Processed dataset not found.")
    st.info("Run python src/unit_economics.py first.")
    st.stop()

# Dashboard heading
st.title("🌙 Zippto Night Owl")
st.caption(
    "Night Delivery Intelligence | India AI Open Round 2"
)

# Sidebar
st.sidebar.title("Dashboard Filters")

cities = st.sidebar.multiselect(
    "Select City",
    sorted(df["city"].unique()),
    default=sorted(df["city"].unique())
)

weeks = st.sidebar.slider(
    "Select Week Range",
    min_value=1,
    max_value=16,
    value=(9, 16)
)

bands = st.sidebar.multiselect(
    "Select Hour Band",
    sorted(df["hour_band"].dropna().unique()),
    default=["Night (00-04)"]
)

groups = st.sidebar.multiselect(
    "Experiment Group",
    sorted(df["experiment_group"].dropna().unique()),
    default=sorted(
        df["experiment_group"].dropna().unique()
    )
)

# Apply filters
filtered = df[
    (df["city"].isin(cities)) &
    (df["week"].between(weeks[0], weeks[1])) &
    (df["hour_band"].isin(bands)) &
    (df["experiment_group"].isin(groups))
].copy()

stores = st.sidebar.multiselect(
    "Select Store",
    sorted(filtered["store_id"].unique()),
    default=sorted(filtered["store_id"].unique())
)

filtered = filtered[
    filtered["store_id"].isin(stores)
]

if filtered.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

# KPI calculations
orders = len(filtered)
gmv = filtered["gmv"].sum()
revenue = filtered["net_revenue"].sum()
cost = filtered["total_cost"].sum()
margin = filtered["contribution_margin"].sum()

aov = gmv / orders
margin_per_order = margin / orders

def money(value):
    return f"₹{value:,.2f}"

# KPI cards
st.subheader("Executive Overview")

c1, c2, c3 = st.columns(3)

c1.metric("Total Orders", f"{orders:,}")
c2.metric("Total GMV", money(gmv))
c3.metric("Average Order Value", money(aov))

c4, c5, c6 = st.columns(3)

c4.metric("Net Revenue", money(revenue))
c5.metric("Total Cost", money(cost))
c6.metric("Contribution Margin", money(margin))

c7, c8, c9 = st.columns(3)

c7.metric("Margin Per Order", money(margin_per_order))

profitable = (
    filtered["contribution_margin"] > 0
).mean() * 100

c8.metric("Profitable Orders", f"{profitable:.2f}%")

c9.metric(
    "Active Customers",
    f"{filtered['customer_id'].nunique():,}"
)

if margin < 0:
    st.error(
        f"Selected operations are losing "
        f"{money(abs(margin))}."
    )
else:
    st.success(
        f"Selected operations generated "
        f"{money(margin)} in contribution margin."
    )

st.divider()

# Dashboard tabs
overview, operations, experiment = st.tabs([
    "Profitability Overview",
    "Store & Delivery Performance",
    "A/B Experiment"
])

with overview:

    st.subheader("Profitability by City")

    city = filtered.groupby("city").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        margin=("contribution_margin", "sum")
    ).reset_index()

    city["margin_per_order"] = (
        city["margin"] / city["orders"]
    )

    fig = px.bar(
        city,
        x="city",
        y="margin",
        color="margin",
        color_continuous_scale=[
            "#ef4444", "#f59e0b", "#22c55e"
        ],
        color_continuous_midpoint=0,
        title="Contribution Margin by City",
        text_auto=".3s"
    )

    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        city.round(2),
        width="stretch",
        hide_index=True
    )

    # Weekly trends
    weekly = filtered.groupby("week").agg(
        orders=("order_id", "count"),
        margin=("contribution_margin", "sum"),
        gmv=("gmv", "sum")
    ).reset_index()

    left, right = st.columns(2)

    with left:
        fig = px.line(
            weekly,
            x="week",
            y="orders",
            markers=True,
            title="Weekly Order Trend"
        )

        st.plotly_chart(
            fig, use_container_width=True
        )

    with right:
        fig = px.line(
            weekly,
            x="week",
            y="margin",
            markers=True,
            title="Weekly Profitability Trend"
        )

        fig.add_hline(
            y=0,
            line_dash="dash"
        )

        st.plotly_chart(
            fig, use_container_width=True
        )

    # Revenue and cost comparison
    financials = pd.DataFrame({
        "Metric": [
            "Net Revenue",
            "Total Cost",
            "Contribution Margin"
        ],
        "Amount": [revenue, cost, margin]
    })

    fig = px.bar(
        financials,
        x="Metric",
        y="Amount",
        color="Metric",
        title="Revenue vs Cost vs Margin",
        text_auto=".3s"
    )

    st.plotly_chart(fig, use_container_width=True)

    # Hourly performance
    hourly = filtered.groupby("hour").agg(
        orders=("order_id", "count"),
        margin=("contribution_margin", "sum")
    ).reset_index()

    fig = px.bar(
        hourly,
        x="hour",
        y="orders",
        title="Order Volume by Hour (IST)"
    )

    st.plotly_chart(fig, use_container_width=True)


with operations:

    st.subheader("Store-Level Profitability")

    store = filtered.groupby(
        ["city", "store_id"]
    ).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        margin=("contribution_margin", "sum")
    ).reset_index()

    store["margin_per_order"] = (
        store["margin"] / store["orders"]
    )

    store = store.sort_values("margin")

    fig = px.bar(
        store,
        x="margin",
        y="store_id",
        color="city",
        orientation="h",
        title="Store Profitability Ranking"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        store.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Delivery Performance")

    delivery = filtered[
        filtered["delivered_minutes"].notna()
    ].copy()

    delivery["on_time"] = (
        delivery["delivered_minutes"] <=
        delivery["promised_minutes"]
    )

    delivery_summary = delivery.groupby("city").agg(
        avg_delivery_minutes=(
            "delivered_minutes", "mean"
        ),
        on_time_rate=("on_time", "mean")
    ).reset_index()

    delivery_summary["on_time_rate"] *= 100

    fig = px.bar(
        delivery_summary,
        x="city",
        y="on_time_rate",
        title="On-Time Delivery Percentage",
        text_auto=".2f"
    )

    fig.update_yaxes(range=[0, 100])

    st.plotly_chart(fig, use_container_width=True)

    # Repeat customers
    customer_orders = filtered.groupby(
        "customer_id"
    )["order_id"].count()

    repeat_rate = (
        customer_orders >= 2
    ).mean() * 100

    st.metric(
        "Repeat Customer Rate",
        f"{repeat_rate:.2f}%"
    )

    st.caption(
        "Repeat customers placed at least two "
        "orders within the selected filters."
    )


with experiment:

    st.subheader("Free Delivery vs Control")

    comparison = filtered.groupby(
        "experiment_group"
    ).agg(
        orders=("order_id", "count"),
        customers=("customer_id", "nunique"),
        gmv=("gmv", "sum"),
        margin=("contribution_margin", "sum")
    ).reset_index()

    comparison["aov"] = (
        comparison["gmv"] / comparison["orders"]
    )

    comparison["margin_per_order"] = (
        comparison["margin"] / comparison["orders"]
    )

    st.dataframe(
        comparison.round(2),
        use_container_width=True,
        hide_index=True
    )

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            comparison,
            x="experiment_group",
            y="orders",
            color="experiment_group",
            title="Orders by Experiment Group"
        )

        st.plotly_chart(
            fig, use_container_width=True
        )

    with right:
        fig = px.bar(
            comparison,
            x="experiment_group",
            y="margin_per_order",
            color="experiment_group",
            title="Margin Per Order by Group"
        )

        st.plotly_chart(
            fig, use_container_width=True
        )

    st.divider()

    st.subheader("Full Experiment Statistical Results")

    st.caption(
        "The following experiment results use all "
        "assigned customers over the full experiment "
        "period and are not affected by sidebar filters."
    )

    experiment_path = ROOT / "reports/experiment"

    test_file = experiment_path / "statistical_tests.csv"

    if test_file.exists():

        tests = pd.read_csv(test_file)

        st.dataframe(
            tests.round(6),
            use_container_width=True,
            hide_index=True
        )

    lift_file = experiment_path / "weekly_lift.csv"

    if lift_file.exists():

        lift = pd.read_csv(lift_file)

        fig = px.line(
            lift,
            x="week",
            y="lift_percentage",
            markers=True,
            title="Free Delivery Novelty Effect"
        )

        fig.add_hline(
            y=0,
            line_dash="dash"
        )

        st.plotly_chart(
            fig, use_container_width=True
        )

        st.info(
            "Weekly order frequency lift is "
            "exploratory evidence of a novelty effect."
        )

# Download aggregated results
st.divider()

st.download_button(
    label="Download City Performance Report",
    data=city.to_csv(index=False),
    file_name="city_performance.csv",
    mime="text/csv"
)

st.caption(
    "Zippto Night Owl | Python · Pandas · "
    "DuckDB · Plotly · Streamlit"
)
st.divider()

st.header("Business Decision Simulator")

st.caption(
    "Eight-week night delivery scenario analysis. "
    "Independent of the sidebar filters."
)

night = df[
    (df["hour"] < 4) &
    (df["week"].between(9, 16))
].copy()

base_orders = len(night)
base_margin = night["contribution_margin"].sum()

fixed_cost = 2060800

variable_cost = (
    night["total_cost"].sum() - fixed_cost
)

variable_margin = (
    night["net_revenue"].sum() - variable_cost
) / base_orders

col1, col2, col3 = st.columns(3)

with col1:
    growth = st.slider(
        "Order Volume Growth (%)",
        -30, 100, 0, 5
    )

with col2:
    fee = st.slider(
        "Additional Average Delivery Fee (₹)",
        0, 40, 0
    )

with col3:
    reduction = st.slider(
        "Fixed Cost Reduction (%)",
        0, 50, 0, 5
    )

projected_orders = base_orders * (
    1 + growth / 100
)

projected_fixed_cost = fixed_cost * (
    1 - reduction / 100
)

projected_margin = (
    projected_orders * (variable_margin + fee)
    - projected_fixed_cost
)

improvement = projected_margin - base_margin

a, b, c = st.columns(3)

a.metric(
    "Projected Orders",
    f"{projected_orders:,.0f}"
)

b.metric(
    "Projected Margin",
    money(projected_margin)
)

c.metric(
    "Margin Improvement",
    money(improvement)
)

scenario = pd.DataFrame({
    "Scenario": ["Current", "Projected"],
    "Margin": [base_margin, projected_margin]
})

fig = px.bar(
    scenario,
    x="Scenario",
    y="Margin",
    color="Scenario",
    title="Current vs Projected Profitability",
    text_auto=".3s"
)

fig.add_hline(y=0, line_dash="dash")

st.plotly_chart(fig, use_container_width=True)

if projected_margin >= 0:
    st.success(
        "This scenario reaches break-even "
        "or positive contribution margin."
    )
else:
    st.warning(
        "This scenario remains loss-making."
    )

st.caption(
    "Scenario estimates, not forecasts. "
    "Assumes constant basket economics and "
    "variable cost per order. Order volume and "
    "delivery fee changes are independent inputs."
)

# Store Break-Even Analysis

from pathlib import Path

st.divider()
st.header("Store Break-Even Analysis")

st.caption(
    "Full eight-week night delivery period. "
    "Independent of main dashboard filters."
)

be_path = Path(__file__).resolve().parents[1] / (
    "reports/business_questions/Q11_break_even_volume.csv"
)

be = pd.read_csv(be_path)

be["additional_orders_needed"] = (
    be["break_even_orders_per_night"]
    - be["current_orders_per_night"]
).clip(lower=0)

be["required_growth_pct"] = (
    be["additional_orders_needed"]
    / be["current_orders_per_night"] * 100
)

closest = be.loc[be["required_growth_pct"].idxmin()]

c1, c2, c3 = st.columns(3)

c1.metric("Stores Analyzed", len(be))

c2.metric(
    "Stores Below Break-Even",
    int((be["additional_orders_needed"] > 0).sum())
)

c3.metric("Closest to Break-Even", closest["store_id"])

be_city = st.selectbox(
    "Select City for Break-Even Analysis",
    ["All Cities"] + sorted(be["city"].unique())
)

selected_be = be.copy()

if be_city != "All Cities":
    selected_be = be[be["city"] == be_city].copy()

selected_be = selected_be.sort_values(
    "required_growth_pct"
)

fig = px.bar(
    selected_be,
    x="store_id",
    y=[
        "current_orders_per_night",
        "break_even_orders_per_night"
    ],
    barmode="group",
    title="Current vs Break-Even Orders",
    labels={
        "store_id": "Store",
        "value": "Orders per Night",
        "variable": "Metric"
    },
    color_discrete_sequence=["#38BDF8", "#F59E0B"]
)

st.plotly_chart(fig, width="stretch")

fig = px.bar(
    selected_be,
    x="store_id",
    y="required_growth_pct",
    color="city",
    title="Required Order Volume Growth (%)",
    text_auto=".1f"
)

st.plotly_chart(fig, width="stretch")

st.subheader("Detailed Break-Even Report")

st.dataframe(
    selected_be.round(2),
    width="stretch",
    hide_index=True
)

st.download_button(
    "Download Break-Even Report",
    data=selected_be.to_csv(index=False),
    file_name="store_break_even_report.csv",
    mime="text/csv"
)

st.caption(
    "Estimates assume unchanged variable margin "
    "per order and fixed nightly operating costs."
)


# Four-Week Demand and Profitability Forecast

from pathlib import Path

st.divider()

st.header("Four-Week Demand & Profitability Forecast")

st.caption(
    "Forecast for weeks 17-20 based on eight weeks "
    "of historical night delivery data. "
    "Independent of the main dashboard filters."
)

forecast_dir = (
    Path(__file__).resolve().parents[1]
    / "reports/forecasting"
)

forecast = pd.read_csv(
    forecast_dir / "four_week_forecast.csv"
)

historical = pd.read_csv(
    forecast_dir / "historical_weekly_data.csv"
)

accuracy = pd.read_csv(
    forecast_dir / "model_accuracy.csv"
)

scenarios = pd.read_csv(
    forecast_dir / "scenario_analysis.csv"
)

assumptions = pd.read_csv(
    forecast_dir / "forecast_assumptions.csv"
)

# 1. Forecast summary metrics

total_orders = forecast["predicted_orders"].sum()

total_gmv = forecast["predicted_gmv"].sum()

total_margin = forecast["predicted_margin"].sum()

selected_model = assumptions.iloc[0]["selected_model"]

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Predicted Orders",
    f"{total_orders:,.0f}"
)

c2.metric(
    "Predicted GMV",
    f"₹{total_gmv:,.2f}"
)

c3.metric(
    "Predicted Margin",
    f"₹{total_margin:,.2f}"
)

c4.metric(
    "Selected Model",
    selected_model
)

if total_margin < 0:
    st.error(
        f"Night delivery is projected to lose "
        f"₹{abs(total_margin):,.2f} "
        f"over the next four weeks."
    )
else:
    st.success(
        f"Projected profit: ₹{total_margin:,.2f}"
    )


# 2. Historical vs predicted demand

st.subheader("Historical vs Forecasted Demand")

history_chart = historical[[
    "week", "orders"
]].copy()

history_chart["type"] = "Historical"

future_chart = forecast[[
    "week", "predicted_orders"
]].rename(
    columns={"predicted_orders": "orders"}
)

# Connect the forecast to the final historical week

last_week = history_chart[[
    "week", "orders"
]].tail(1)

future_chart = pd.concat(
    [last_week, future_chart],
    ignore_index=True
)

future_chart["type"] = "Forecast"

demand_chart = pd.concat(
    [history_chart, future_chart],
    ignore_index=True
)

fig = px.line(
    demand_chart,
    x="week",
    y="orders",
    color="type",
    line_dash="type",
    markers=True,
    title="Weekly Night Delivery Demand",
    color_discrete_map={
        "Historical": "#38BDF8",
        "Forecast": "#F59E0B"
    },
    labels={
        "week": "Week",
        "orders": "Number of Orders",
        "type": "Data Type"
    }
)

fig.add_vline(
    x=16,
    line_dash="dot",
    line_color="gray"
)

st.plotly_chart(fig, width="stretch")


# 3. Weekly profitability forecast

st.subheader("Predicted Weekly Profitability")

fig = px.bar(
    forecast,
    x="week",
    y="predicted_margin",
    text_auto=".2s",
    title="Projected Contribution Margin",
    labels={
        "week": "Forecast Week",
        "predicted_margin": "Contribution Margin (INR)"
    },
    color_discrete_sequence=[
        "#EF4444" if total_margin < 0 else "#22C55E"
    ]
)

st.plotly_chart(fig, width="stretch")

st.dataframe(
    forecast.round(2),
    width="stretch",
    hide_index=True
)


# 4. Model accuracy comparison

st.subheader("Forecast Model Evaluation")

accuracy = accuracy.sort_values("MAE")

fig = px.bar(
    accuracy,
    x="model",
    y="MAE",
    color="model",
    text_auto=".2f",
    title="Model Comparison - Lower MAE is Better"
)

st.plotly_chart(fig, width="stretch")

st.dataframe(
    accuracy.round(2),
    width="stretch",
    hide_index=True
)

st.info(
    f"{selected_model} was selected because it "
    "achieved the lowest mean absolute error "
    "during rolling historical backtesting."
)


# 5. Scenario analysis

st.subheader("Business Scenario Analysis")

fig = px.bar(
    scenarios,
    x="scenario",
    y="predicted_margin",
    color="scenario",
    text_auto=".2s",
    title="Four-Week Profitability Scenarios",
    color_discrete_map={
        "Pessimistic": "#EF4444",
        "Baseline": "#F59E0B",
        "Optimistic": "#38BDF8"
    },
    labels={
        "scenario": "Scenario",
        "predicted_margin": "Contribution Margin (INR)"
    }
)

st.plotly_chart(fig, width="stretch")

st.dataframe(
    scenarios.round(2),
    width="stretch",
    hide_index=True
)


# 6. Forecast assumptions

with st.expander("Forecast Assumptions and Limitations"):

    st.dataframe(
        assumptions.round(2),
        width="stretch",
        hide_index=True
    )

    st.markdown("""
    - Only eight weeks of night delivery history.
    - Four one-week backtesting observations.
    - All 16 night-enabled stores remain operational.
    - Rider and packaging costs remain unchanged.
    - Revenue per order remains constant.
    - Optimistic scenario assumes 10% demand growth.
    - Pessimistic scenario assumes 10% demand decline.
    - Scenarios are not statistical confidence intervals.
    - Unexpected market changes are not included.
    """)


# 7. Download forecast report

st.download_button(
    "Download Four-Week Forecast",
    data=forecast.to_csv(index=False),
    file_name="four_week_forecast.csv",
    mime="text/csv"
)
