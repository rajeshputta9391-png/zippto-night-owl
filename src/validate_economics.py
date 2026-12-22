
import pandas as pd
import json

df = pd.read_csv("data/processed/cleaned_orders.csv")
stores = pd.read_csv("data/stores.csv")

with open("data/cost_sheet.json") as file:
    costs = json.load(file)

print("\n1. Cost rules:")
print(costs)

print("\n2. Dataset date range:")
print(df["date"].min())
print(df["date"].max())

print("\n3. Delivered night orders by period:")
night = df[(df["hour"] < 4) &
           (df["status"] == "DELIVERED")]

print(night["period"].value_counts())

print("\n4. Night orders by date:")
print(night.groupby("date").size().head(15))

print("\n5. Refund matching:")
refunds = df[df["status"] == "REFUNDED"].copy()

refunds["original_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

delivered = df[df["status"] == "DELIVERED"]

matched = refunds["original_id"].isin(delivered["order_id"])

print("Total refunds:", len(refunds))
print("Matched refunds:", matched.sum())
print("Unmatched refunds:", (~matched).sum())

print("\n6. Cancelled order financial values:")
cancelled = df[df["status"] == "CANCELLED"]
print(cancelled[["gmv", "discount", "delivery_fee"]].sum())

print("\n7. Night-enabled stores:")
print(stores.groupby("city")["night_enabled"].sum())

print("\n8. Night orders by store type:")
night = night.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

print(night.groupby(
    ["period", "night_enabled"]
).size())

print("\n9. Post-launch store-night coverage:")

post = night[
    (night["period"] == "Post-launch") &
    (night["night_enabled"] == True)
]

print("Active store-nights:",
      post.groupby(["store_id", "date"]).ngroups)

print("\n10. Refund financial values:")
print(refunds[["gmv", "discount", "delivery_fee"]].sum())
