
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

source = ROOT / "data/processed/order_economics.csv"
output = ROOT / "data/processed/dashboard_data.parquet"

df = pd.read_csv(source)

print("Original rows:", len(df))
print("Original columns:", len(df.columns))

# Remove fields not needed for dashboard analysis
remove_columns = [
    "rider_id",
    "created_at",
    "created_at_ist",
    "source_system",
    "promo_code"
]

df = df.drop(columns=remove_columns, errors="ignore")

# Replace original customer identifiers
# Preserve repeat customer calculations
df["customer_id"] = pd.factorize(df["customer_id"])[0] + 1

# Replace original order identifiers
df["order_id"] = range(1, len(df) + 1)

# Validate dataset
assert len(df) == 316981
assert df["order_id"].is_unique

# Validate night profitability
night = df[
    (df["hour"] < 4) &
    (df["period"] == "Post-launch")
]

assert len(night) == 29343

assert abs(
    night["contribution_margin"].sum() - (-714893.05)
) < 0.01

# Export compressed dataset
df.to_parquet(
    output,
    index=False,
    compression="zstd"
)

original_size = source.stat().st_size / 1024**2
compressed_size = output.stat().st_size / 1024**2

print("\nDEPLOYMENT DATASET CREATED")
print("Total rows:", len(df))
print("Total columns:", len(df.columns))
print("Unique customers:", df["customer_id"].nunique())
print("Night orders:", len(night))
print("Night margin:", round(night["contribution_margin"].sum(), 2))
print("Original size:", round(original_size, 2), "MB")
print("Compressed size:", round(compressed_size, 2), "MB")
print("Size reduction:",
      round((1 - compressed_size / original_size) * 100, 2), "%")
print("Saved to:", output)
