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
st.markdown("""<style>
.stApp {background:#090f1c;color:#e2e8f0;}
.block-container {padding-top:2.5rem;max-width:1500px;}
[data-testid="stSidebar"] {background:#111c2e;border-right:1px solid #263449;}
[data-testid="stMetric"] {background:#111c2e;border:1px solid #263449;border-radius:12px;padding:18px;}
[data-testid="stMetricValue"] {font-size:clamp(18px,2vw,29px);font-weight:700;color:#f8fafc;}
[data-testid="stMetricLabel"] {color:#94a3b8;}
h1,h2,h3 {letter-spacing:-.025em;}
[data-testid="stCaptionContainer"] {color:#94a3b8;}
</style>""",unsafe_allow_html=True)
import plotly.io as pio
pio.templates.default = "plotly_dark"
def chart(fig):
    fig.update_layout(paper_bgcolor="#111c2e",plot_bgcolor="#111c2e",font=dict(color="#cbd5e1"),margin=dict(l=30,r=25,t=65,b=35),title_font_size=17,legend_title_text="")
    fig.update_xaxes(gridcolor="#263449")
    fig.update_yaxes(gridcolor="#263449")
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False})
ROOT = Path(__file__).resolve().parent.parent


# Load processed data


@st.cache_data
def load_data():
    import subprocess
    import sys

    data_path = ROOT / "data/processed/dashboard_data.parquet"

    if not data_path.exists():
        with st.spinner("Preparing Zippto dataset. Please wait..."):

            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "src/prepare_deployment.py")
                ],
                cwd=ROOT,
                check=True
            )

            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "src/export_dashboard_data.py")
                ],
                cwd=ROOT,
                check=True
            )

    return pd.read_parquet(data_path)
  

try:
    df = load_data()
except FileNotFoundError:
    st.error("Processed dataset not found.")
    st.info("Run python src/export_dashboard_data.py first.")
    st.stop()


st.sidebar.markdown("### ZIP P TO / NIGHT OWL".replace("ZIP P TO", "ZIPPTO"))
st.sidebar.caption("STRATEGY & OPERATIONS INTELLIGENCE")
page = st.sidebar.radio("Workspace", ["Executive Overview", "Profitability Analysis", "Store & Delivery Operations", "Experiment Intelligence", "Decision Simulator", "Demand Forecasting", "Business Questions", "Customer Intelligence", "Data Quality & Methodology"])
st.title("Zippto Night Owl")
st.caption("STRATEGY & OPERATIONS INTELLIGENCE  /  INDIA AI OPEN · ROUND 2")
st.divider()
def money(value):
    return f"{'−' if value < 0 else ''}₹{abs(value):,.2f}"

operation_tab = st.sidebar.radio("Operations view", ["Store performance", "Break-even analysis"]) if page == "Store & Delivery Operations" else None
if page in ["Executive Overview", "Profitability Analysis", "Experiment Intelligence"] or operation_tab == "Store performance":
    # Sidebar
    st.sidebar.markdown("### Analysis filters")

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

else:
    st.sidebar.info("This workspace uses the full analysis period; global filters do not apply.")

if page == "Executive Overview":
    # KPI cards
    st.header("Executive Performance Overview")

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
            f"Selected operations recorded a contribution loss of "
            f"{money(abs(margin))}."
        )
    else:
        st.success(
            f"Selected operations generated "
            f"{money(margin)} in contribution margin."
        )

    st.divider()
    st.caption("Metrics reflect the selected filters. Contribution margin includes allocated store costs.")
    repeat = filtered.groupby("customer_id")["order_id"].count().ge(2).mean()*100
    on_time = (filtered["delivered_minutes"] <= filtered["promised_minutes"]).mean()*100
    x,y = st.columns(2)
    x.metric("Repeat customer rate", f"{repeat:.2f}%")
    y.metric("On-time delivery", f"{on_time:.2f}%")
    financial = pd.DataFrame({"Metric":["Net revenue","Total cost","Contribution margin"],"INR":[revenue,cost,margin]})
    fig = px.bar(financial,x="Metric",y="INR",color="Metric",color_discrete_sequence=["#38bdf8","#94a3b8","#f87171" if margin<0 else "#22c55e"],title="Financial performance")
    chart(fig)

elif page == "Profitability Analysis":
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

    chart(fig)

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

        chart(fig)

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

        chart(fig)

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

    chart(fig)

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

    chart(fig)
    st.download_button("Download City Performance Report",city.to_csv(index=False),file_name="city_performance.csv",mime="text/csv")

elif page == "Store & Delivery Operations":
    if operation_tab == "Store performance":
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

        chart(fig)

        st.dataframe(
            store.round(2),
            width="stretch",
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

        chart(fig)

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
    else:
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

        chart(fig)

        fig = px.bar(
            selected_be,
            x="store_id",
            y="required_growth_pct",
            color="city",
            title="Required Order Volume Growth (%)",
            text_auto=".1f"
        )

        chart(fig)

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

elif page == "Experiment Intelligence":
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
        width="stretch",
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

        chart(fig)

    with right:
        fig = px.bar(
            comparison,
            x="experiment_group",
            y="margin_per_order",
            color="experiment_group",
            title="Margin Per Order by Group"
        )

        chart(fig)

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
            width="stretch",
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

        chart(fig)

        st.info(
            "Weekly order frequency lift is "
            "exploratory evidence of a novelty effect."
        )

elif page == "Decision Simulator":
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

    chart(fig)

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

elif page == "Demand Forecasting":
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
        money(total_margin)
    )

    c4.metric(
        "Selected Model",
        selected_model
    )

    if total_margin < 0:
        st.error(
            f"Night delivery is projected to lose "
            f"₹{abs(total_margin):,.2f} "
            f"during forecast weeks 17–20 (23 Nov–20 Dec 2026)."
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

    chart(fig)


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

    chart(fig)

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

    chart(fig)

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

    chart(fig)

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

elif page == "Business Questions":
    st.header("Official 12 Business Questions")

    st.caption(
        "Answers calculated using cleaned delivered orders "
        "and the official business definitions."
    )

    official_dir = (
        Path(__file__).resolve().parents[1]
        / "reports/official_questions"
    )

    official_answers = pd.read_csv(
        official_dir / "official_answers.csv"
    )

    st.metric(
        "Official Questions Answered",
        f"{len(official_answers)} / 12"
    )

    st.markdown("""
    **Business definitions**

    - Night: 00:00 to 04:00 IST (end exclusive).
    - Day: All remaining hours.
    - Launch date: 28 September 2026.
    - Population: Cleaned delivered orders.
    - Independent of the main dashboard filters.
    """)

    # Official question selector

    question_options = (
        official_answers["question_id"]
        + " - "
        + official_answers["question"]
    ).tolist()

    selected_question = st.selectbox(
        "Select a Business Question",
        question_options,
        key="official_question_selector"
    )

    question_id = selected_question.split(" - ", 1)[0]

    selected_row = official_answers[
        official_answers["question_id"] == question_id
    ].iloc[0]

    st.subheader(selected_row["question"])

    # Display the selected answer

    answer_data = pd.read_csv(
        official_dir / f"{question_id}_answer.csv"
    )

    st.dataframe(
        answer_data,
        width="stretch",
        hide_index=True
    )

    # Display the SQL query

    with st.expander("View SQL Query"):

        st.code(
            selected_row["sql_query"],
            language="sql"
        )

    # Download individual answer

    st.download_button(
        "Download Selected Answer",
        data=answer_data.to_csv(index=False),
        file_name=f"{question_id}_answer.csv",
        mime="text/csv",
        key="download_official_answer"
    )

    # Display all answers

    with st.expander("View All 12 Business Answers"):

        st.dataframe(
            official_answers[
                ["question_id", "question", "answer"]
            ],
            width="stretch",
            hide_index=True
        )

    # Download complete answer table

    st.download_button(
        "Download All 12 Answers and SQL Queries",
        data=official_answers.to_csv(index=False),
        file_name="official_answers.csv",
        mime="text/csv",
        key="download_all_official_answers"
    )

elif page == "Customer Intelligence":
    st.header("Customer Intelligence")
    st.caption("Eight weeks before and after launch | Full customer cohort; independent of sidebar filters")
    folder = ROOT / "reports/customer_behaviour"
    try:
        segments = pd.read_csv(folder / "customer_segment_summary.csv")
        cann = pd.read_csv(folder / "cannibalization_analysis.csv").iloc[0]
        cities_customer = pd.read_csv(folder / "city_customer_behaviour.csv")
        demand = pd.read_csv(folder / "weekly_demand_trends.csv")
    except FileNotFoundError:
        st.error("Customer reports missing. Run python src/customer_behaviour.py first.")
        st.stop()
    adopters = segments.loc[segments["segment"] == "Night adopter"].iloc[0]
    total = segments["customers"].sum()
    a, b, c, d = st.columns(4)
    a.metric("Night adopters", f"{adopters['customers']:,.0f}")
    b.metric("Adoption rate", f"{adopters['customers']/total:.2%}")
    c.metric("Adopter order growth", f"{adopters['total_order_change_pct']:+.2f}%")
    d.metric("Potential displacement", f"{cann['potential_displacement_pct']:.2f}%")
    left, right = st.columns(2)
    with left:
        chart(px.pie(segments, names="segment", values="customers", hole=.6, title="Customer adoption"))
    with right:
        chart(px.bar(segments, x="segment", y=["pre_orders_per_customer", "post_total_orders_per_customer"], barmode="group", title="Orders per customer: before vs after", labels={"value":"Orders per customer", "variable":"Period"}))
    fig = px.line(demand, x="week", y=["day_orders", "night_orders", "total_orders"], markers=True, title="Weekly demand before and after launch", labels={"value":"Orders", "variable":"Demand"})
    fig.add_vline(x=8.5, line_dash="dash", annotation_text="Launch")
    chart(fig)
    chart(px.bar(cities_customer, x="city", y="total_order_change_pct", color="segment", barmode="group", title="Customer order growth by city", labels={"total_order_change_pct":"Order growth (%)"}))
    st.subheader("Potential daytime cannibalization")
    a, b, c = st.columns(3)
    a.metric("Expected daytime orders", f"{cann['expected_post_day_orders']:,.0f}")
    b.metric("Potential displaced orders", f"{cann['potential_displaced_day_orders']:,.0f}")
    c.metric("Estimated incremental orders", f"{cann['estimated_incremental_orders']:,.0f}")
    st.info("Daytime demand remained relatively stable while night demand increased. Evaluate targeted pricing and operating cost reductions before expanding.")
    st.warning("Observational comparison: adoption is not randomly assigned. Estimated displacement and incremental orders are not causal effects.")
    with st.expander("Detailed customer analysis"):
        st.dataframe(segments.round(2), width="stretch", hide_index=True)
        st.dataframe(cities_customer.round(2), width="stretch", hide_index=True)
        st.markdown((folder / "methodology.md").read_text(encoding="utf-8"))
    for filename in ["customer_segment_summary.csv", "cannibalization_analysis.csv", "city_customer_behaviour.csv", "weekly_demand_trends.csv"]:
        st.download_button("Download " + filename, (folder / filename).read_bytes(), file_name=filename, mime="text/csv", key="customer_" + filename)

elif page == "Data Quality & Methodology":
    st.header("Data Quality & Methodology")
    st.caption("Audit trail, business definitions and analytical limitations")
    audit = ROOT / "reports/data_quality_report.csv"
    if audit.exists():
        st.dataframe(pd.read_csv(audit),width="stretch",hide_index=True)
        st.download_button("Download quality audit",audit.read_bytes(),file_name=audit.name,mime="text/csv")
    st.markdown("""
    **Business definitions**
    - Night: 00:00–04:00 IST (end exclusive); day: all other hours.
    - Launch: 28 September 2026. Official answers use cleaned delivered orders.
    - Net GMV deducts matched refunds; contribution margin deducts rider, packaging and night store costs.
    - Experiment frequency includes all assigned users, including zero-order users.
    - Forecast scenarios are not confidence intervals; only eight historical night weeks are available.
    - Filtered contribution margins use allocated fixed costs and do not represent avoidable costs.
    """)
st.divider()
st.caption("ZIPPTO NIGHT OWL  •  India AI Open Round 2  •  Python / DuckDB / Streamlit")
