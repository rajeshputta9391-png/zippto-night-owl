
import pandas as pd
from pathlib import Path

# Create output folders
Path("data/processed").mkdir(parents=True, exist_ok=True)
Path("reports").mkdir(exist_ok=True)

# Load original data
df = pd.read_csv("data/orders.csv")

audit = []
original_rows = len(df)

print("Original rows:", original_rows)

# 1. Remove exact duplicate rows
before = len(df)
df = df.drop_duplicates().copy()

audit.append({
    "issue": "Exact duplicate rows",
    "rows_affected": before - len(df),
    "fix": "Removed identical rows",
    "rows_before": before,
    "rows_after": len(df)
})

# 2. Standardize city names
city_map = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

old_city = df["city"].copy()

df["city"] = df["city"].str.strip().str.lower().map(city_map)

assert df["city"].notna().all(), "Unknown city found"

audit.append({
    "issue": "Inconsistent city names",
    "rows_affected": int((old_city != df["city"]).sum()),
    "fix": "Standardized city names",
    "rows_before": len(df),
    "rows_after": len(df)
})

# 3. Convert timestamps to IST
utc_mask = df["created_at"].str.endswith("Z")

utc_time = pd.to_datetime(
    df.loc[utc_mask, "created_at"],
    utc=True,
    errors="raise"
)

ist_time = pd.to_datetime(
    df.loc[~utc_mask, "created_at"],
    errors="raise"
)

df["created_at_ist"] = pd.Series(
    pd.NaT,
    index=df.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

df.loc[utc_mask, "created_at_ist"] = (
    utc_time.dt.tz_convert("Asia/Kolkata")
)

df.loc[~utc_mask, "created_at_ist"] = (
    ist_time.dt.tz_localize("Asia/Kolkata")
)

audit.append({
    "issue": "Mixed timezones",
    "rows_affected": int(utc_mask.sum()),
    "fix": "Converted UTC timestamps to IST",
    "rows_before": len(df),
    "rows_after": len(df)
})

# 4. Remove normalized duplicate orders
before = len(df)

compare_columns = [
    col for col in df.columns
    if col not in ["created_at", "source_system"]
]

df = df.drop_duplicates(
    subset=compare_columns
).copy()

audit.append({
    "issue": "Cross-system duplicate orders",
    "rows_affected": before - len(df),
    "fix": "Removed matching normalized records",
    "rows_before": before,
    "rows_after": len(df)
})

# Check unresolved duplicate order IDs
remaining = df[df["order_id"].duplicated(keep=False)]

if not remaining.empty:
    remaining.to_csv(
        "reports/unresolved_duplicates.csv",
        index=False
    )
    raise ValueError(
        "Conflicting order IDs found. Check reports folder."
    )

# 5. Remove test orders
before = len(df)

df = df[df["is_test"] == False].copy()

audit.append({
    "issue": "Test orders",
    "rows_affected": before - len(df),
    "fix": "Excluded test transactions",
    "rows_before": before,
    "rows_after": len(df)
})

# 6. Handle missing promo codes
missing_promos = df["promo_code"].isna().sum()

df["promo_code"] = df["promo_code"].fillna("NO_PROMO")

audit.append({
    "issue": "Missing promo codes",
    "rows_affected": int(missing_promos),
    "fix": "Labelled missing codes as NO_PROMO",
    "rows_before": len(df),
    "rows_after": len(df)
})

# 7. Preserve refund records
df["is_refund"] = df["status"] == "REFUNDED"

audit.append({
    "issue": "Negative refund records",
    "rows_affected": int(df["is_refund"].sum()),
    "fix": "Preserved as financial adjustments",
    "rows_before": len(df),
    "rows_after": len(df)
})

# 8. Preserve missing delivery times
audit.append({
    "issue": "Missing delivery times",
    "rows_affected": int(df["delivered_minutes"].isna().sum()),
    "fix": "Preserved missing delivery times",
    "rows_before": len(df),
    "rows_after": len(df)
})

# 9. Create useful analysis columns
df["date"] = df["created_at_ist"].dt.date
df["hour"] = df["created_at_ist"].dt.hour
df["day_name"] = df["created_at_ist"].dt.day_name()

df["hour_band"] = pd.cut(
    df["hour"],
    bins=[0, 4, 6, 22, 24],
    labels=[
        "Night (00-04)",
        "Early Morning (04-06)",
        "Day (06-22)",
        "Late Evening (22-24)"
    ],
    right=False
)

df["is_night"] = df["hour"] < 4

# Experiment assignment date
launch_date = pd.Timestamp(
    "2026-09-28",
    tz="Asia/Kolkata"
)

df["period"] = "Pre-launch"

df.loc[
    df["created_at_ist"] >= launch_date,
    "period"
] = "Post-launch"

# 10. Validate cleaned data
assert df["order_id"].is_unique
assert df["city"].nunique() == 4
assert df["created_at_ist"].notna().all()
assert df["is_test"].sum() == 0

# 11. Save cleaned dataset
df.to_csv(
    "data/processed/cleaned_orders.csv",
    index=False
)

# 12. Save data quality report
audit_df = pd.DataFrame(audit)

audit_df.to_csv(
    "reports/data_quality_report.csv",
    index=False
)

# Display final results
print("\nDATA CLEANING COMPLETED")

print("\nOriginal rows:", original_rows)
print("Cleaned rows:", len(df))
print("Total removed:", original_rows - len(df))

print("\nRemaining duplicate IDs:")
print(df["order_id"].duplicated().sum())

print("\nCity counts:")
print(df["city"].value_counts())

print("\nOrder status:")
print(df["status"].value_counts())

print("\nHour bands:")
print(df["hour_band"].value_counts())

print("\nLaunch periods:")
print(df["period"].value_counts())

print("\nData quality report:")
print(audit_df.to_string(index=False))

print("\nFiles saved successfully!")
