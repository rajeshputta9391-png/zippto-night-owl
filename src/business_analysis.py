
import duckdb
from pathlib import Path

con = duckdb.connect(
    "data/processed/zippto.duckdb",
    read_only=True
)

Path("reports/business_questions").mkdir(
    parents=True, exist_ok=True
)

# Common filter for post-launch night orders
night = """
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16
"""

queries = {

    # Q1: Overall night profitability
    "Q01_night_profitability": f"""
        SELECT
            COUNT(*) AS total_orders,
            ROUND(SUM(gmv), 2) AS gmv,
            ROUND(SUM(net_revenue), 2) AS revenue,
            ROUND(SUM(total_cost), 2) AS total_cost,
            ROUND(SUM(contribution_margin), 2) AS margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE {night}
    """,

    # Q2: City-wise profitability
    "Q02_city_profitability": f"""
        SELECT
            city,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS aov,
            ROUND(SUM(contribution_margin), 2) AS total_margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE {night}
        GROUP BY city
        ORDER BY total_margin DESC
    """,

    # Q3: Store-wise profitability
    "Q03_store_profitability": f"""
        SELECT
            city,
            store_id,
            COUNT(*) AS orders,
            ROUND(SUM(store_cost), 2) AS fixed_cost,
            ROUND(SUM(contribution_margin), 2) AS total_margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE {night}
        GROUP BY city, store_id
        ORDER BY total_margin DESC
    """,

    # Q4: Hourly performance
    "Q04_hourly_performance": f"""
        SELECT
            hour,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS aov,
            ROUND(SUM(contribution_margin), 2) AS total_margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE {night}
        GROUP BY hour
        ORDER BY hour
    """,

    # Q5: Weekly profitability trend
    "Q05_weekly_trend": f"""
        SELECT
            week,
            COUNT(*) AS orders,
            ROUND(SUM(gmv), 2) AS gmv,
            ROUND(SUM(contribution_margin), 2) AS total_margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE {night}
        GROUP BY week
        ORDER BY week
    """,

    # Q6: Day vs night comparison
    "Q06_day_vs_night": """
        SELECT
            hour_band,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS aov,
            ROUND(AVG(total_cost), 2) AS cost_per_order,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE week BETWEEN 9 AND 16
        GROUP BY hour_band
        ORDER BY margin_per_order DESC
    """,

    # Q7: Experiment group profitability
    "Q07_experiment_profitability": f"""
        SELECT
            experiment_group,
            COUNT(*) AS orders,
            COUNT(DISTINCT customer_id) AS customers,
            ROUND(AVG(gmv), 2) AS aov,
            ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
            ROUND(SUM(contribution_margin), 2) AS total_margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE {night}
        GROUP BY experiment_group
    """,

    # Q8: On-time delivery performance
    "Q08_delivery_performance": f"""
        SELECT
            city,
            COUNT(*) AS orders,
            ROUND(AVG(delivered_minutes), 2) AS avg_delivery_minutes,
            ROUND(
                100.0 * AVG(
                    CASE WHEN on_time THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS on_time_percentage
        FROM order_economics
        WHERE {night}
        GROUP BY city
        ORDER BY on_time_percentage DESC
    """,

    # Q9: Repeat night customers
    "Q09_repeat_customers": f"""
        WITH customer_orders AS (
            SELECT
                experiment_group,
                customer_id,
                COUNT(*) AS order_count
            FROM order_economics
            WHERE {night}
            GROUP BY experiment_group, customer_id
        )
        SELECT
            experiment_group,
            COUNT(*) AS active_customers,
            SUM(
                CASE WHEN order_count >= 2 THEN 1 ELSE 0 END
            ) AS repeat_customers,
            ROUND(
                100.0 * AVG(
                    CASE WHEN order_count >= 2 THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS repeat_rate
        FROM customer_orders
        GROUP BY experiment_group
    """,

    # Q10: Refund impact
    "Q10_refund_impact": f"""
        SELECT
            city,
            COUNT(*) AS orders,
            SUM(
                CASE WHEN refund_amount < 0 THEN 1 ELSE 0 END
            ) AS refunded_orders,
            ROUND(-SUM(refund_amount), 2) AS refunded_gmv,
            ROUND(-SUM(refund_adjustment), 2) AS revenue_lost
        FROM order_economics
        WHERE {night}
        GROUP BY city
        ORDER BY revenue_lost DESC
    """,

    # Q11: Break-even order volume
    "Q11_break_even_volume": f"""
        WITH store_summary AS (
            SELECT
                city,
                store_id,
                COUNT(*) AS orders,
                COUNT(DISTINCT date) AS nights,
                AVG(
                    net_revenue - rider_cost - packaging_cost
                ) AS variable_margin
            FROM order_economics
            WHERE {night}
            GROUP BY city, store_id
        )
        SELECT
            city,
            store_id,
            ROUND(1.0 * orders / nights, 2) AS current_orders_per_night,
            ROUND(variable_margin, 2) AS variable_margin,
            CASE
                WHEN variable_margin > 0
                THEN CEIL(2300.0 / variable_margin)
                ELSE NULL
            END AS break_even_orders_per_night
        FROM store_summary
        ORDER BY city, store_id
    """,

    # Q12: Rank stores by financial performance
    "Q12_store_ranking": f"""
        WITH store_margin AS (
            SELECT
                city,
                store_id,
                SUM(contribution_margin) AS total_margin
            FROM order_economics
            WHERE {night}
            GROUP BY city, store_id
        )
        SELECT
            RANK() OVER (
                ORDER BY total_margin ASC
            ) AS review_priority,
            city,
            store_id,
            ROUND(total_margin, 2) AS total_margin,
            CASE
                WHEN total_margin < 0 THEN 'Review'
                ELSE 'Positive contribution'
            END AS recommendation
        FROM store_margin
        ORDER BY review_priority
    """
}

# Execute all SQL queries
for name, query in queries.items():

    print("\n" + "=" * 60)
    print(name)
    print("=" * 60)

    result = con.execute(query).df()

    print(result.to_string(index=False))

    result.to_csv(
        f"reports/business_questions/{name}.csv",
        index=False
    )

    Path(
        f"reports/business_questions/{name}.sql"
    ).write_text(query.strip(), encoding="utf-8")

con.close()

print("\nAll 12 business queries completed!")
print("Results saved in reports/business_questions/")
