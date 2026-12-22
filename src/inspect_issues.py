
import pandas as pd

df = pd.read_csv("data/orders.csv")

df = df.drop_duplicates()

print("\n1. Rows after removing exact duplicates:")
print(len(df))

print("\n2. Remaining repeated order IDs:")
print(df["order_id"].duplicated().sum())

print("\n3. Sample repeated orders:")
dup = df[df["order_id"].duplicated(keep=False)]
print(dup.sort_values("order_id").head(20).to_string(index=False))

print("\n4. Repeated order status:")
print(dup["status"].value_counts())

print("\n5. Timestamp formats:")
df["is_utc"] = df["created_at"].str.endswith("Z")
print(df.groupby(["source_system", "is_utc"]).size())

print("\n6. Refund samples:")
print(df[df["status"] == "REFUNDED"].head(5).to_string(index=False))

print("\n7. Test orders after deduplication:")
print(df["is_test"].sum())

print("\n8. Store information:")
stores = pd.read_csv("data/stores.csv")
print(stores.to_string(index=False))

print("\n9. Customer columns:")
customers = pd.read_csv("data/customers.csv")
print(customers.columns.tolist())

print("\n10. Experiment assignment:")
exp = pd.read_csv("data/experiment_assignment.csv")
print(exp.head())
print(exp.columns.tolist())

print("\n11. Rider costs:")
print(pd.read_csv("data/cost_rider_by_hour.csv"))
