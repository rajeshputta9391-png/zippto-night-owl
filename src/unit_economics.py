
import pandas as pd
import numpy as np
import json

# Load datasets
df = pd.read_csv("data/processed/cleaned_orders.csv")
stores = pd.read_csv("data/stores.csv")
rider_costs = pd.read_csv("data/cost_rider_by_hour.csv")
experiment = pd.read_csv("data/experiment_assignment.csv")

with open("data/cost_sheet.json") as file:
    costs = json.load(file)

# Read cost rules
gross_margin = costs["gross_margin_on_goods"]
packaging = costs["packaging_cost_per_order"]
night_store_cost = costs["night_store_cost_per_store_per_night_inr"]

# Separate completed orders and refunds
orders = df[df["status"] == "DELIVERED"].copy()
refunds = df[df["status"] == "REFUNDED"].copy()

# Match refunds with original orders
refunds["original_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

refund_summary = refunds.groupby("original_id")["gmv"].sum()

orders["refund_amount"] = (
    orders["order_id"].map(refund_summary).fillna(0)
)

# Calculate revenue
orders["net_gmv"] = orders["gmv"] + orders["refund_amount"]

orders["revenue_before_refunds"] = (
    (orders["gmv"] - orders["discount"]) * gross_margin
    + orders["delivery_fee"]
)

orders["refund_adjustment"] = (
    orders["refund_amount"] * gross_margin
)

orders["net_revenue"] = (
    orders["revenue_before_refunds"]
    + orders["refund_adjustment"]
)

# Join rider costs
orders = orders.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

orders["rider_cost"] = orders["rider_cost_per_order"]

# Packaging cost
orders["packaging_cost"] = packaging

# Join store information
orders = orders.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

# Convert date column
orders["date"] = pd.to_datetime(orders["date"])

launch_date = pd.Timestamp("2026-09-28")
end_date = pd.Timestamp("2026-11-23")

# Identify eligible night orders
night_mask = (
    (orders["hour"] < 4) &
    (orders["night_enabled"] == True) &
    (orders["date"] >= launch_date) &
    (orders["date"] < end_date)
)

# Count orders for each store-night
night_counts = (
    orders.loc[night_mask]
    .groupby(["store_id", "date"])
    .size()
    .rename("night_order_count")
    .reset_index()
)

orders = orders.merge(
    night_counts,
    on=["store_id", "date"],
    how="left",
    validate="many_to_one"
)

# Recalculate mask after merge
night_mask = (
    (orders["hour"] < 4) &
    (orders["night_enabled"] == True) &
    (orders["date"] >= launch_date) &
    (orders["date"] < end_date)
)

# Allocate store costs
orders["store_cost"] = 0.0

orders.loc[night_mask, "store_cost"] = (
    night_store_cost /
    orders.loc[night_mask, "night_order_count"]
)

# Validate store-night coverage
expected_nights = (end_date - launch_date).days

expected_store_nights = (
    stores["night_enabled"].sum() * expected_nights
)

actual_store_nights = len(night_counts)

assert actual_store_nights == expected_store_nights, (
    "Missing store-nights: fixed costs need adjustment"
)

# Total operating cost
orders["total_cost"] = (
    orders["rider_cost"] +
    orders["packaging_cost"] +
    orders["store_cost"]
)

# Contribution margin
orders["contribution_margin"] = (
    orders["net_revenue"] - orders["total_cost"]
)

# Join experiment group
orders = orders.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Create week number
orders["week"] = (
    (orders["date"] - pd.Timestamp("2026-08-03"))
    .dt.days // 7 + 1
)

# On-time delivery
orders["on_time"] = (
    orders["delivered_minutes"] <=
    orders["promised_minutes"]
)

# Validation checks
assert orders["order_id"].is_unique
assert orders["rider_cost"].notna().all()
assert orders["night_enabled"].notna().all()
assert orders["experiment_group"].notna().all()

assert np.isclose(
    orders["store_cost"].sum(),
    expected_store_nights * night_store_cost
)

assert np.isclose(
    orders["refund_amount"].sum(),
    refunds["gmv"].sum()
)

# Use complete post-launch weeks
post = orders[
    (orders["date"] >= launch_date) &
    (orders["date"] < end_date)
].copy()

# Summary by hour band
summary = post.groupby("hour_band").agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    net_gmv=("net_gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    total_cost=("total_cost", "sum"),
    total_margin=("contribution_margin", "sum"),
    margin_per_order=("contribution_margin", "mean"),
    aov=("gmv", "mean")
).round(2)

# Summary by city and hour band
city_summary = post.groupby(
    ["city", "hour_band"]
).agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    total_margin=("contribution_margin", "sum"),
    margin_per_order=("contribution_margin", "mean")
).round(2)

# Save outputs
orders.to_csv(
    "data/processed/order_economics.csv",
    index=False
)

summary.to_csv("reports/hour_band_economics.csv")
city_summary.to_csv("reports/city_economics.csv")

# Print results
print("\nUNIT ECONOMICS COMPLETED")

print("\n1. Total completed orders:", len(orders))

print("\n2. Total refund adjustments:")
print(round(orders["refund_adjustment"].sum(), 2))

print("\n3. Total night store cost:")
print(round(orders["store_cost"].sum(), 2))

print("\n4. Post-launch economics by hour band:")
print(summary.to_string())

print("\n5. Economics by city:")
print(city_summary.to_string())

night = post[post["hour"] < 4]

print("\n6. NIGHT DELIVERY RESULTS")
print("Night orders:", len(night))
print("GMV:", round(night["gmv"].sum(), 2))
print("Net revenue:", round(night["net_revenue"].sum(), 2))
print("Total cost:", round(night["total_cost"].sum(), 2))

print("Total margin:",
      round(night["contribution_margin"].sum(), 2))

print("Margin per order:",
      round(night["contribution_margin"].mean(), 2))

print("Profitable orders:",
      (night["contribution_margin"] > 0).sum())

print("Loss-making orders:",
      (night["contribution_margin"] < 0).sum())

print("\n7. Records outside complete 16 weeks:")
print((orders["date"] >= end_date).sum())

print("\nFiles saved successfully!")
