import pandas as pd

df = pd.read_csv("data/orders.csv")

print("\n1. Total records:")
print(len(df))

print("\n2. Duplicate rows:")
print(df.duplicated().sum())

print("\n3. Duplicate order IDs:")
print(df["order_id"].duplicated().sum())

print("\n4. City names:")
print(df["city"].value_counts())

print("\n5. Order status:")
print(df["status"].value_counts())

print("\n6. Test orders:")
print(df["is_test"].value_counts())

print("\n7. Negative GMV:")
print((df["gmv"] < 0).sum())

print("\n8. Negative discounts:")
print((df["discount"] < 0).sum())

print("\n9. Negative delivery fees:")
print((df["delivery_fee"] < 0).sum())

print("\n10. Source systems:")
print(df["source_system"].value_counts())

print("\n11. Timestamp samples by source:")
print(df.groupby("source_system")["created_at"].head(5))

print("\n12. Missing delivery time by status:")
print(df[df["delivered_minutes"].isna()]["status"].value_counts())