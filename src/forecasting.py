
import pandas as pd
import numpy as np
from pathlib import Path
from statsmodels.tsa.holtwinters import SimpleExpSmoothing

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "reports" / "forecasting"
OUTPUT.mkdir(parents=True, exist_ok=True)

# 1. Load historical data

df = pd.read_csv(
    ROOT / "reports/business_questions/Q05_weekly_trend.csv"
)

df = df.sort_values("week").reset_index(drop=True)

orders = df["orders"].to_numpy(dtype=float)

print("\n1. HISTORICAL DATA")
print(df.to_string(index=False))


# 2. Forecasting models

def naive(values, steps):
    return np.repeat(values[-1], steps)


def moving_average(values, steps):
    history = list(values)
    predictions = []

    for i in range(steps):
        prediction = np.mean(history[-3:])
        predictions.append(prediction)
        history.append(prediction)

    return np.array(predictions)


def linear_regression(values, steps):
    x = np.arange(len(values))

    slope, intercept = np.polyfit(x, values, 1)

    future_x = np.arange(
        len(values),
        len(values) + steps
    )

    return slope * future_x + intercept


def exponential_smoothing(values, steps):
    model = SimpleExpSmoothing(
        values,
        initialization_method="estimated"
    ).fit(optimized=True)

    return np.asarray(model.forecast(steps))


models = {
    "Naive": naive,
    "Moving Average": moving_average,
    "Linear Regression": linear_regression,
    "Exponential Smoothing": exponential_smoothing
}


# 3. Compare model accuracy
# Train on earlier weeks and predict the next week

results = []

for name, model in models.items():

    actual = []
    predicted = []

    for i in range(4, len(orders)):

        training = orders[:i]

        prediction = model(training, 1)[0]

        actual.append(orders[i])
        predicted.append(max(0, prediction))

    actual = np.array(actual)
    predicted = np.array(predicted)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))

    rmse = np.sqrt(np.mean(errors ** 2))

    mape = np.mean(
        np.abs(errors / actual)
    ) * 100

    results.append({
        "model": name,
        "MAE": mae,
        "RMSE": rmse,
        "MAPE": mape
    })


accuracy = pd.DataFrame(results)

accuracy = accuracy.sort_values("MAE")

print("\n2. MODEL ACCURACY")
print(accuracy.round(2).to_string(index=False))

best_model = accuracy.iloc[0]["model"]

print("\nBest model:", best_model)


# 4. Forecast next four weeks

future_orders = models[best_model](orders, 4)

future_orders = np.maximum(
    0,
    np.rint(future_orders)
).astype(int)

future_weeks = np.arange(
    df["week"].max() + 1,
    df["week"].max() + 5
)


# 5. Calculate financial assumptions

stores = 16
nightly_store_cost = 2300
rider_cost = 58
packaging_cost = 7

weekly_fixed_cost = (
    stores * nightly_store_cost * 7
)

variable_cost_per_order = (
    rider_cost + packaging_cost
)

historical_orders = df["orders"].sum()

historical_fixed_cost = (
    weekly_fixed_cost * len(df)
)

historical_variable_cost = (
    historical_orders * variable_cost_per_order
)

historical_margin = df["total_margin"].sum()

historical_revenue = (
    historical_margin
    + historical_fixed_cost
    + historical_variable_cost
)

aov = df["gmv"].sum() / historical_orders

revenue_per_order = (
    historical_revenue / historical_orders
)

print("\n3. FINANCIAL ASSUMPTIONS")

print("Average order value:", round(aov, 2))

print(
    "Revenue per order:",
    round(revenue_per_order, 2)
)

print("Weekly fixed cost:", weekly_fixed_cost)

print(
    "Variable cost per order:",
    variable_cost_per_order
)


# 6. Create financial forecasts

forecast = pd.DataFrame({
    "week": future_weeks,
    "predicted_orders": future_orders
})

forecast["predicted_gmv"] = (
    forecast["predicted_orders"] * aov
)

forecast["predicted_revenue"] = (
    forecast["predicted_orders"] * revenue_per_order
)

forecast["variable_cost"] = (
    forecast["predicted_orders"]
    * variable_cost_per_order
)

forecast["fixed_cost"] = weekly_fixed_cost

forecast["total_cost"] = (
    forecast["variable_cost"]
    + forecast["fixed_cost"]
)

forecast["predicted_margin"] = (
    forecast["predicted_revenue"]
    - forecast["total_cost"]
)

forecast["margin_per_order"] = (
    forecast["predicted_margin"]
    / forecast["predicted_orders"].replace(0, np.nan)
)


# 7. Scenario analysis

scenarios = []

for scenario, multiplier in [
    ("Pessimistic", 0.90),
    ("Baseline", 1.00),
    ("Optimistic", 1.10)
]:

    scenario_orders = int(
        round(future_orders.sum() * multiplier)
    )

    revenue = scenario_orders * revenue_per_order

    cost = (
        scenario_orders * variable_cost_per_order
        + weekly_fixed_cost * 4
    )

    scenarios.append({
        "scenario": scenario,
        "predicted_orders": scenario_orders,
        "predicted_gmv": scenario_orders * aov,
        "predicted_revenue": revenue,
        "total_cost": cost,
        "predicted_margin": revenue - cost
    })

scenario_df = pd.DataFrame(scenarios)


# 8. Display results

print("\n4. FOUR-WEEK FORECAST")

print(
    forecast.round(2).to_string(index=False)
)

print("\n5. SCENARIO ANALYSIS")

print(
    scenario_df.round(2).to_string(index=False)
)

print("\n6. FORECAST SUMMARY")

print(
    "Total predicted orders:",
    forecast["predicted_orders"].sum()
)

print(
    "Total predicted GMV:",
    round(forecast["predicted_gmv"].sum(), 2)
)

print(
    "Total predicted margin:",
    round(forecast["predicted_margin"].sum(), 2)
)


# 9. Save reports

accuracy.round(4).to_csv(
    OUTPUT / "model_accuracy.csv",
    index=False
)

forecast.round(2).to_csv(
    OUTPUT / "four_week_forecast.csv",
    index=False
)

scenario_df.round(2).to_csv(
    OUTPUT / "scenario_analysis.csv",
    index=False
)

df.to_csv(
    OUTPUT / "historical_weekly_data.csv",
    index=False
)

pd.DataFrame([{
    "selected_model": best_model,
    "aov": aov,
    "revenue_per_order": revenue_per_order,
    "weekly_fixed_cost": weekly_fixed_cost,
    "variable_cost_per_order": variable_cost_per_order
}]).to_csv(
    OUTPUT / "forecast_assumptions.csv",
    index=False
)

print("\nFORECASTING COMPLETED SUCCESSFULLY")
print("Reports saved in reports/forecasting/")
