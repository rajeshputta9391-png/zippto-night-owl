
import pandas as pd

orders = pd.read_csv("data/orders.csv")

print("First 5 orders:")
print(orders.head())

print("\nTotal rows and columns:")
print(orders.shape)

print("\nColumn names:")
print(orders.columns.tolist())

print("\nData types:")
print(orders.dtypes)

print("\nMissing values:")
print(orders.isnull().sum())

print("\nDuplicate rows:")
print(orders.duplicated().sum())
