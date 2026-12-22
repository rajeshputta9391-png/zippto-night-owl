
import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest
from pathlib import Path

Path("reports/experiment").mkdir(
    parents=True, exist_ok=True
)

# 1. Load datasets
orders = pd.read_csv(
    "data/processed/order_economics.csv"
)

assignment = pd.read_csv(
    "data/experiment_assignment.csv"
)

customers = pd.read_csv("data/customers.csv")

assert assignment["customer_id"].is_unique
assert customers["customer_id"].is_unique

# 2. Check randomization
print("\n1. EXPERIMENT GROUP SIZES")

group_sizes = assignment["experiment_group"].value_counts()

print(group_sizes)

chi2, srm_p = stats.chisquare(group_sizes.values)

print("Sample ratio mismatch p-value:", round(srm_p, 6))

# Check city balance
balance = assignment.merge(
    customers,
    on="customer_id",
    validate="one_to_one"
)

city_balance = pd.crosstab(
    balance["city"],
    balance["experiment_group"]
)

print("\n2. CITY BALANCE")
print(city_balance)

chi2, city_p, _, _ = stats.chi2_contingency(city_balance)

print("City balance p-value:", round(city_p, 6))

city_balance.to_csv(
    "reports/experiment/city_balance.csv"
)

# 3. Select post-launch night orders
night = orders[
    (orders["week"].between(9, 16)) &
    (orders["hour"] < 4)
].copy()

# 4. Calculate customer-level metrics
customer_metrics = night.groupby("customer_id").agg(
    night_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    total_margin=("contribution_margin", "sum")
).reset_index()

# Include customers with zero orders
analysis = assignment.merge(
    customer_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

metrics = [
    "night_orders",
    "total_gmv",
    "total_margin"
]

analysis[metrics] = analysis[metrics].fillna(0)

analysis["converted"] = (
    analysis["night_orders"] > 0
).astype(int)

analysis["repeat_customer"] = (
    analysis["night_orders"] >= 2
).astype(int)

# 5. Group-level summary
summary = analysis.groupby("experiment_group").agg(
    assigned_customers=("customer_id", "count"),
    active_customers=("converted", "sum"),
    repeat_customers=("repeat_customer", "sum"),
    conversion_rate=("converted", "mean"),
    orders=("night_orders", "sum"),
    orders_per_customer=("night_orders", "mean"),
    total_gmv=("total_gmv", "sum"),
    total_margin=("total_margin", "sum"),
    margin_per_customer=("total_margin", "mean")
)

summary["aov"] = (
    summary["total_gmv"] / summary["orders"]
)

summary["margin_per_order"] = (
    summary["total_margin"] / summary["orders"]
)

summary["repeat_rate"] = (
    summary["repeat_customers"] /
    summary["active_customers"]
)

summary["conversion_rate"] *= 100
summary["repeat_rate"] *= 100

print("\n3. EXPERIMENT SUMMARY")
print(summary.round(4).to_string())

summary.to_csv(
    "reports/experiment/experiment_summary.csv"
)

# 6. Separate experiment groups
control = analysis[
    analysis["experiment_group"] == "control"
]

treatment = analysis[
    analysis["experiment_group"] == "free_delivery"
]

results = []

# 7. Conversion rate significance test
p_control = control["converted"].mean()
p_treatment = treatment["converted"].mean()

difference = p_treatment - p_control

z, p_value = proportions_ztest(
    [
        treatment["converted"].sum(),
        control["converted"].sum()
    ],
    [len(treatment), len(control)]
)

se = np.sqrt(
    p_treatment * (1 - p_treatment) / len(treatment)
    + p_control * (1 - p_control) / len(control)
)

results.append({
    "metric": "Conversion rate (percentage points)",
    "control": p_control * 100,
    "free_delivery": p_treatment * 100,
    "difference": difference * 100,
    "ci_lower": (difference - 1.96 * se) * 100,
    "ci_upper": (difference + 1.96 * se) * 100,
    "p_value": p_value
})

# 8. Welch's t-test for customer-level metrics
def compare_means(metric, label):

    a = treatment[metric]
    b = control[metric]

    difference = a.mean() - b.mean()

    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)

    se = np.sqrt(va + vb)

    dof = (va + vb)**2 / (
        va**2 / (len(a) - 1)
        + vb**2 / (len(b) - 1)
    )

    critical = stats.t.ppf(0.975, dof)

    test = stats.ttest_ind(
        a, b, equal_var=False
    )

    results.append({
        "metric": label,
        "control": b.mean(),
        "free_delivery": a.mean(),
        "difference": difference,
        "ci_lower": difference - critical * se,
        "ci_upper": difference + critical * se,
        "p_value": test.pvalue
    })


compare_means(
    "night_orders",
    "Orders per assigned customer"
)

compare_means(
    "total_margin",
    "Margin per assigned customer"
)

compare_means(
    "repeat_customer",
    "Repeat purchase probability"
)

# 9. AOV comparison
# Customer-level ratio variance accounts for
# multiple orders from the same customer.

def ratio_stats(group, numerator):

    x = group[numerator]
    y = group["night_orders"]

    ratio = x.sum() / y.sum()

    residual = x - ratio * y

    variance = (
        residual.var(ddof=1) /
        (len(group) * y.mean()**2)
    )

    return ratio, variance


for numerator, label in [
    ("total_gmv", "Average order value"),
    ("total_margin", "Margin per order")
]:

    r1, v1 = ratio_stats(treatment, numerator)
    r0, v0 = ratio_stats(control, numerator)

    difference = r1 - r0
    se = np.sqrt(v1 + v0)

    p_value = 2 * stats.norm.sf(
        abs(difference / se)
    )

    results.append({
        "metric": label,
        "control": r0,
        "free_delivery": r1,
        "difference": difference,
        "ci_lower": difference - 1.96 * se,
        "ci_upper": difference + 1.96 * se,
        "p_value": p_value
    })

# 10. Save statistical test results
test_results = pd.DataFrame(results)

test_results["significant"] = (
    test_results["p_value"] < 0.05
)

print("\n4. STATISTICAL TEST RESULTS")
print(test_results.round(6).to_string(index=False))

test_results.to_csv(
    "reports/experiment/statistical_tests.csv",
    index=False
)

# 11. Weekly experiment performance
weekly = night.groupby(
    ["week", "experiment_group"]
).agg(
    orders=("order_id", "count"),
    active_customers=("customer_id", "nunique"),
    total_margin=("contribution_margin", "sum"),
    margin_per_order=("contribution_margin", "mean")
).reset_index()

weekly["assigned_customers"] = (
    weekly["experiment_group"].map(group_sizes)
)

weekly["orders_per_customer"] = (
    weekly["orders"] /
    weekly["assigned_customers"]
)

weekly["conversion_rate"] = (
    100 * weekly["active_customers"] /
    weekly["assigned_customers"]
)

weekly["margin_per_customer"] = (
    weekly["total_margin"] /
    weekly["assigned_customers"]
)

print("\n5. WEEKLY EXPERIMENT PERFORMANCE")
print(weekly.round(4).to_string(index=False))

weekly.to_csv(
    "reports/experiment/weekly_experiment.csv",
    index=False
)

# 12. Check novelty effect
weekly_pivot = weekly.pivot(
    index="week",
    columns="experiment_group",
    values="orders_per_customer"
)

weekly_pivot["lift_percentage"] = (
    (weekly_pivot["free_delivery"] /
     weekly_pivot["control"] - 1) * 100
)

print("\n6. WEEKLY ORDER FREQUENCY LIFT")
print(weekly_pivot.round(4))

weekly_pivot.to_csv(
    "reports/experiment/weekly_lift.csv"
)

# 13. Validate customer totals
assert len(analysis) == len(assignment)

assert analysis["night_orders"].sum() == len(night)

assert np.isclose(
    analysis["total_margin"].sum(),
    night["contribution_margin"].sum()
)

analysis.to_csv(
    "reports/experiment/customer_metrics.csv",
    index=False
)

print("\nEXPERIMENT ANALYSIS COMPLETED")
print("All validation checks passed!")
print("Results saved in reports/experiment/")
