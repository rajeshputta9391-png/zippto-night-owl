
import duckdb
import pandas as pd
from pathlib import Path

# Project paths

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "reports/customer_behaviour"
OUTPUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(
    str(ROOT / "data/processed/zippto.duckdb"),
    read_only=True
)

# Customer-level analysis
# Include customers with zero orders

customer_sql = """
WITH order_summary AS (
    SELECT
        customer_id,

        COUNT(*) FILTER (
            WHERE date < DATE '2026-09-28'
            AND hour >= 4
        ) AS pre_day_orders,

        COUNT(*) FILTER (
            WHERE date >= DATE '2026-09-28'
            AND hour >= 4
        ) AS post_day_orders,

        COUNT(*) FILTER (
            WHERE date >= DATE '2026-09-28'
            AND hour < 4
        ) AS post_night_orders,

        COALESCE(SUM(gmv) FILTER (
            WHERE date < DATE '2026-09-28'
            AND hour >= 4
        ), 0) AS pre_day_gmv,

        COALESCE(SUM(gmv) FILTER (
            WHERE date >= DATE '2026-09-28'
            AND hour >= 4
        ), 0) AS post_day_gmv,

        COALESCE(SUM(gmv) FILTER (
            WHERE date >= DATE '2026-09-28'
            AND hour < 4
        ), 0) AS post_night_gmv

    FROM order_economics

    WHERE date >= DATE '2026-08-03'
      AND date < DATE '2026-11-23'

    GROUP BY customer_id
)

SELECT
    c.customer_id,
    c.city,

    COALESCE(o.pre_day_orders, 0)
        AS pre_day_orders,

    COALESCE(o.post_day_orders, 0)
        AS post_day_orders,

    COALESCE(o.post_night_orders, 0)
        AS post_night_orders,

    COALESCE(o.pre_day_gmv, 0)
        AS pre_day_gmv,

    COALESCE(o.post_day_gmv, 0)
        AS post_day_gmv,

    COALESCE(o.post_night_gmv, 0)
        AS post_night_gmv

FROM customers c

LEFT JOIN order_summary o
    ON c.customer_id = o.customer_id

WHERE CAST(c.signup_date AS DATE)
    <= DATE '2026-08-03'
"""

customers = con.execute(customer_sql).df()

print("\n1. CUSTOMER POPULATION")
print("Eligible customers:", len(customers))

# Customer segmentation

customers["segment"] = "Non-adopter"

customers.loc[
    customers["post_night_orders"] > 0,
    "segment"
] = "Night adopter"

customers["post_total_orders"] = (
    customers["post_day_orders"]
    + customers["post_night_orders"]
)

customers["day_order_change"] = (
    customers["post_day_orders"]
    - customers["pre_day_orders"]
)

customers["total_order_change"] = (
    customers["post_total_orders"]
    - customers["pre_day_orders"]
)

customers["day_gmv_change"] = (
    customers["post_day_gmv"]
    - customers["pre_day_gmv"]
)

print("\n2. CUSTOMER SEGMENTS")

print(customers["segment"].value_counts())


# Percentage change helper

def pct_change(before, after):
    if before == 0:
        return float("nan")

    return (after - before) / before * 100


# Aggregate segment analysis

def summarize(data):

    results = []

    for segment, group in data.groupby("segment"):

        count = len(group)

        pre_day = group["pre_day_orders"].sum()
        post_day = group["post_day_orders"].sum()
        night = group["post_night_orders"].sum()

        post_total = post_day + night

        pre_gmv = group["pre_day_gmv"].sum()
        post_gmv = group["post_day_gmv"].sum()

        results.append({

            "segment": segment,

            "customers": count,

            "pre_day_orders": pre_day,

            "post_day_orders": post_day,

            "post_night_orders": night,

            "post_total_orders": post_total,

            "pre_orders_per_customer":
                pre_day / count,

            "post_day_orders_per_customer":
                post_day / count,

            "post_total_orders_per_customer":
                post_total / count,

            "day_order_change_pct":
                pct_change(pre_day, post_day),

            "total_order_change_pct":
                pct_change(pre_day, post_total),

            "pre_day_gmv": pre_gmv,

            "post_day_gmv": post_gmv,

            "day_gmv_change_pct":
                pct_change(pre_gmv, post_gmv)

        })

    return pd.DataFrame(results)


summary = summarize(customers)

print("\n3. CUSTOMER BEHAVIOUR SUMMARY")

print(summary.round(2).to_string(index=False))


# Potential cannibalization analysis

adopters = customers[
    customers["segment"] == "Night adopter"
]

non_adopters = customers[
    customers["segment"] == "Non-adopter"
]

pre_day = adopters["pre_day_orders"].sum()
post_day = adopters["post_day_orders"].sum()
night_orders = adopters["post_night_orders"].sum()

control_pre = non_adopters["pre_day_orders"].sum()
control_post = non_adopters["post_day_orders"].sum()

assert control_pre > 0, "No comparison baseline"
assert night_orders > 0, "No night orders"

comparison_growth = (
    control_post / control_pre
)

expected_day_orders = (
    pre_day * comparison_growth
)

potential_displaced_orders = max(
    0,
    expected_day_orders - post_day
)

estimated_incremental_orders = (
    post_day + night_orders
    - expected_day_orders
)

displacement_pct = (
    potential_displaced_orders
    / night_orders * 100
)

cannibalization = pd.DataFrame([{

    "night_adopters": len(adopters),

    "pre_day_orders": pre_day,

    "actual_post_day_orders": post_day,

    "comparison_day_growth_pct":
        (comparison_growth - 1) * 100,

    "expected_post_day_orders":
        expected_day_orders,

    "post_night_orders": night_orders,

    "potential_displaced_day_orders":
        potential_displaced_orders,

    "estimated_incremental_orders":
        estimated_incremental_orders,

    "potential_displacement_pct":
        displacement_pct

}])

print("\n4. POTENTIAL DAYTIME CANNIBALIZATION")

print(
    cannibalization.round(2)
    .to_string(index=False)
)


# City-level customer behaviour

city_results = []

for city, group in customers.groupby("city"):

    result = summarize(group)

    result.insert(0, "city", city)

    city_results.append(result)

city_summary = pd.concat(
    city_results,
    ignore_index=True
)

print("\n5. CITY-LEVEL CUSTOMER BEHAVIOUR")

print(
    city_summary[
        [
            "city",
            "segment",
            "customers",
            "day_order_change_pct",
            "total_order_change_pct"
        ]
    ].round(2).to_string(index=False)
)


# Weekly daytime and nighttime demand

weekly_sql = """
SELECT
    CAST(
        FLOOR(
            DATE_DIFF(
                'day',
                DATE '2026-08-03',
                date
            ) / 7
        ) + 1 AS INTEGER
    ) AS week,

    CASE
        WHEN date < DATE '2026-09-28'
        THEN 'Pre-launch'
        ELSE 'Post-launch'
    END AS period,

    COUNT(*) FILTER (
        WHERE hour >= 4
    ) AS day_orders,

    COUNT(*) FILTER (
        WHERE hour < 4
    ) AS night_orders,

    COUNT(*) AS total_orders

FROM order_economics

WHERE date >= DATE '2026-08-03'
  AND date < DATE '2026-11-23'

GROUP BY 1, 2

ORDER BY week
"""

weekly = con.execute(weekly_sql).df()

print("\n6. WEEKLY ORDER TRENDS")

print(weekly.to_string(index=False))


# Save aggregate reports

summary.round(4).to_csv(
    OUTPUT / "customer_segment_summary.csv",
    index=False
)

cannibalization.round(4).to_csv(
    OUTPUT / "cannibalization_analysis.csv",
    index=False
)

city_summary.round(4).to_csv(
    OUTPUT / "city_customer_behaviour.csv",
    index=False
)

weekly.to_csv(
    OUTPUT / "weekly_demand_trends.csv",
    index=False
)

(OUTPUT / "customer_cohort.sql").write_text(
    customer_sql.strip() + ";",
    encoding="utf-8"
)

(OUTPUT / "weekly_demand.sql").write_text(
    weekly_sql.strip() + ";",
    encoding="utf-8"
)


# Document methodology

methodology = """
# Customer Behaviour Analysis

## Analysis periods

Pre-launch: 3 August to 27 September 2026.
Post-launch: 28 September to 22 November 2026.

Both periods contain eight weeks.

## Customer cohorts

Night adopters placed at least one delivered
night order after launch.

Non-adopters placed no delivered night orders
after launch.

Only customers registered by the beginning of
the pre-launch period are included in the
customer cohort comparison.

## Method

Compare daytime order frequency before and
after launch.

Use the observed daytime demand growth among
non-adopters as an exploratory benchmark for
expected daytime demand among night adopters.

## Limitations

Night adoption is not randomly assigned.

The groups may differ in purchasing behaviour,
location, preferences and baseline activity.

Estimated displacement is observational and
does not establish a causal relationship.

The weekly demand report covers all customers,
while the cohort reports use eligible customers.

No customer-level records are exported.
"""

(OUTPUT / "methodology.md").write_text(
    methodology.strip(),
    encoding="utf-8"
)

con.close()

print("\n" + "=" * 60)

print("CUSTOMER BEHAVIOUR ANALYSIS COMPLETED")

print("Reports saved in reports/customer_behaviour/")

print("=" * 60)
