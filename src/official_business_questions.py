
import duckdb
import pandas as pd
import json
from pathlib import Path

# Project paths

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "reports" / "official_questions"

OUTPUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(
    str(ROOT / "data/processed/zippto.duckdb"),
    read_only=True
)

raw_path = (ROOT / "data/orders.csv").as_posix()
audit_path = (
    ROOT / "reports/data_quality_report.csv"
).as_posix()

# Read cost rules

with open(ROOT / "data/cost_sheet.json") as file:
    costs = json.load(file)

night_cost = costs[
    "night_store_cost_per_store_per_night_inr"
]

# Official definitions

post_launch = "date >= DATE '2026-09-28'"

night = f"{post_launch} AND hour < 4"

day_night = """
    CASE
        WHEN hour < 4 THEN 'Night'
        ELSE 'Day'
    END
"""

# Validate the dataset

assert con.execute("""
    SELECT COUNT(*) = COUNT(DISTINCT order_id)
    FROM order_economics
""").fetchone()[0]

assert con.execute("""
    SELECT COUNT(*)
    FROM order_economics
    WHERE status <> 'DELIVERED'
""").fetchone()[0] == 0


# Validate fixed store costs

enabled_stores = con.execute("""
    SELECT COUNT(*)
    FROM stores
    WHERE night_enabled = TRUE
""").fetchone()[0]

expected_fixed_cost = (
    enabled_stores * 56 * night_cost
)

allocated_fixed_cost = con.execute(f"""
    SELECT SUM(store_cost)
    FROM order_economics
    WHERE {post_launch}
""").fetchone()[0]

print("\nFIXED COST VALIDATION")

print("Night-enabled stores:", enabled_stores)
print("Expected fixed cost:", expected_fixed_cost)
print("Allocated fixed cost:", allocated_fixed_cost)

assert abs(
    expected_fixed_cost - allocated_fixed_cost
) < 0.01, "Fixed cost allocation mismatch"


# Official business questions

questions = {

    "Q01": (
        "Delivered orders after cleaning",
        """
        SELECT
            COUNT(*) AS delivered_orders
        FROM order_economics
        """
    ),

    "Q02": (
        "Net GMV by city since launch, ranked",
        f"""
        SELECT
            RANK() OVER (
                ORDER BY SUM(net_gmv) DESC
            ) AS city_rank,
            city,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(-SUM(refund_amount), 2)
                AS refunded_gmv,
            ROUND(SUM(net_gmv), 2) AS net_gmv
        FROM order_economics
        WHERE {post_launch}
        GROUP BY city
        ORDER BY city_rank
        """
    ),

    "Q03": (
        "Share of night orders since launch",
        f"""
        SELECT
            COUNT(*) AS total_orders,
            COUNT(*) FILTER (
                WHERE hour < 4
            ) AS night_orders,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE hour < 4
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS night_order_share_pct
        FROM order_economics
        WHERE {post_launch}
        """
    ),

    "Q04": (
        "Average order value of night and day orders",
        f"""
        SELECT
            {day_night} AS order_period,
            COUNT(*) AS orders,
            ROUND(SUM(gmv), 2) AS total_gmv,
            ROUND(AVG(gmv), 2) AS aov
        FROM order_economics
        WHERE {post_launch}
        GROUP BY order_period
        ORDER BY order_period
        """
    ),

    "Q05": (
        "On-time delivery percentage for night and day",
        f"""
        SELECT
            {day_night} AS order_period,
            COUNT(*) AS delivered_orders,

            COUNT(*) FILTER (
                WHERE delivered_minutes
                    <= promised_minutes
            ) AS on_time_orders,

            COUNT(*) FILTER (
                WHERE delivered_minutes IS NULL
                   OR promised_minutes IS NULL
            ) AS missing_delivery_times,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE delivered_minutes
                        <= promised_minutes
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS on_time_pct

        FROM order_economics
        WHERE {post_launch}
        GROUP BY order_period
        ORDER BY order_period
        """
    ),

    "Q06": (
        "Contribution margin per order for night and day",
        f"""
        WITH fixed_cost AS (
            SELECT
                COUNT(*) * 56 * {night_cost}
                    AS total_night_fixed_cost
            FROM stores
            WHERE night_enabled = TRUE
        ),

        economics AS (
            SELECT
                {day_night} AS order_period,
                COUNT(*) AS orders,
                SUM(net_revenue) AS net_revenue,
                SUM(rider_cost) AS rider_cost,
                SUM(packaging_cost) AS packaging_cost
            FROM order_economics
            WHERE {post_launch}
            GROUP BY order_period
        ),

        calculated AS (
            SELECT
                economics.*,
                CASE
                    WHEN order_period = 'Night'
                    THEN total_night_fixed_cost
                    ELSE 0
                END AS store_cost
            FROM economics
            CROSS JOIN fixed_cost
        )

        SELECT
            order_period,
            orders,
            ROUND(net_revenue, 2) AS net_revenue,
            ROUND(rider_cost, 2) AS rider_cost,
            ROUND(packaging_cost, 2) AS packaging_cost,
            ROUND(store_cost, 2) AS store_cost,

            ROUND(
                net_revenue - rider_cost
                - packaging_cost - store_cost,
                2
            ) AS total_margin,

            ROUND(
                (
                    net_revenue - rider_cost
                    - packaging_cost - store_cost
                ) / NULLIF(orders, 0),
                2
            ) AS margin_per_order

        FROM calculated
        ORDER BY order_period
        """
    ),

    "Q07": (
        "City with the most negative night margin per order",
        f"""
        SELECT
            city,
            COUNT(*) AS night_orders,
            ROUND(SUM(contribution_margin), 2)
                AS total_margin,
            ROUND(AVG(contribution_margin), 2)
                AS margin_per_order
        FROM order_economics
        WHERE {night}
        GROUP BY city
        ORDER BY AVG(contribution_margin) ASC
        LIMIT 1
        """
    ),

    "Q08": (
        "Night customer repeat rate",
        f"""
        WITH customer_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM order_economics
            WHERE {night}
            GROUP BY customer_id
        )

        SELECT
            COUNT(*) AS night_customers,

            COUNT(*) FILTER (
                WHERE night_orders >= 2
            ) AS repeat_customers,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE night_orders >= 2
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS repeat_rate_pct

        FROM customer_orders
        """
    ),

    "Q09": (
        "Refunded GMV percentage for night and day",
        f"""
        SELECT
            {day_night} AS order_period,
            COUNT(*) AS delivered_orders,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(-SUM(refund_amount), 2)
                AS refunded_gmv,

            ROUND(
                100.0 * (-SUM(refund_amount))
                / NULLIF(SUM(gmv), 0),
                2
            ) AS refund_rate_pct

        FROM order_economics
        WHERE {post_launch}
        GROUP BY order_period
        ORDER BY order_period
        """
    ),

    "Q10": (
        "Duplicate order rows removed",
        f"""
        SELECT
            SUM(
                CASE
                    WHEN issue = 'Exact duplicate rows'
                    THEN rows_affected
                    ELSE 0
                END
            ) AS exact_duplicates,

            SUM(
                CASE
                    WHEN issue =
                        'Cross-system duplicate orders'
                    THEN rows_affected
                    ELSE 0
                END
            ) AS cross_system_duplicates,

            SUM(rows_affected)
                AS total_duplicate_rows_removed

        FROM read_csv_auto('{audit_path}')

        WHERE issue IN (
            'Exact duplicate rows',
            'Cross-system duplicate orders'
        )
        """
    ),

    "Q11": (
        "Raw rows with UTC timestamps",
        f"""
        SELECT
            COUNT(*) AS total_raw_rows,

            COUNT(*) FILTER (
                WHERE RIGHT(
                    TRIM(created_at), 1
                ) = 'Z'
            ) AS utc_timestamp_rows

        FROM read_csv_auto(
            '{raw_path}',
            all_varchar = TRUE
        )
        """
    ),

    "Q12": (
        "Experiment night orders per assigned user and lift",
        f"""
        WITH customer_night_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM order_economics
            WHERE {night}
            GROUP BY customer_id
        ),

        group_metrics AS (
            SELECT
                e.experiment_group,

                COUNT(*) AS assigned_users,

                SUM(
                    COALESCE(n.night_orders, 0)
                ) AS total_night_orders,

                AVG(
                    COALESCE(n.night_orders, 0)
                ) AS orders_per_user

            FROM experiment e

            LEFT JOIN customer_night_orders n
                ON e.customer_id = n.customer_id

            GROUP BY e.experiment_group
        )

        SELECT
            MAX(
                CASE
                    WHEN experiment_group = 'control'
                    THEN assigned_users
                END
            ) AS control_users,

            MAX(
                CASE
                    WHEN experiment_group = 'free_delivery'
                    THEN assigned_users
                END
            ) AS free_delivery_users,

            ROUND(
                MAX(
                    CASE
                        WHEN experiment_group = 'control'
                        THEN orders_per_user
                    END
                ), 6
            ) AS control_orders_per_user,

            ROUND(
                MAX(
                    CASE
                        WHEN experiment_group = 'free_delivery'
                        THEN orders_per_user
                    END
                ), 6
            ) AS free_delivery_orders_per_user,

            ROUND(
                (
                    MAX(
                        CASE
                            WHEN experiment_group =
                                'free_delivery'
                            THEN orders_per_user
                        END
                    )
                    /
                    NULLIF(
                        MAX(
                            CASE
                                WHEN experiment_group =
                                    'control'
                                THEN orders_per_user
                            END
                        ), 0
                    ) - 1
                ) * 100,
                2
            ) AS lift_pct

        FROM group_metrics
        """
    )
}


# Execute queries and generate reports

answers = []

markdown = [
    "# Zippto Night Owl",
    "",
    "## Official 12 Business Questions",
    "",
    "Night: 00:00 to 04:00 IST (end exclusive).",
    "Day: All remaining hours.",
    "Launch date: 28 September 2026.",
    "Population: Cleaned delivered orders.",
    ""
]

for number, (question, sql) in questions.items():

    print("\n" + "=" * 70)
    print(number, "-", question)
    print("=" * 70)

    result = con.execute(sql).df()

    print(result.to_string(index=False))

    # Save individual result

    result.to_csv(
        OUTPUT / f"{number}_answer.csv",
        index=False
    )

    # Make saved SQL paths portable

    portable_sql = sql.strip().replace(
        raw_path,
        "data/orders.csv"
    ).replace(
        audit_path,
        "reports/data_quality_report.csv"
    )

    portable_sql += ";"

    # Save individual SQL query

    (OUTPUT / f"{number}.sql").write_text(
        portable_sql,
        encoding="utf-8"
    )

    # Format answer for the combined table

    answer_text = " | ".join(
        ", ".join(
            f"{column}: {value}"
            for column, value in row.items()
        )
        for row in result.to_dict("records")
    )

    answers.append({
        "question_id": number,
        "question": question,
        "answer": answer_text,
        "sql_query": portable_sql
    })

    # Add answer and SQL to Markdown report

    markdown.extend([
        f"### {number}. {question}",
        "",
        "```text",
        result.to_string(index=False),
        "```",
        "",
        "**SQL Query**",
        "",
        "```sql",
        portable_sql,
        "```",
        ""
    ])


# Save combined answer table

answer_table = pd.DataFrame(answers)

answer_table.to_csv(
    OUTPUT / "official_answers.csv",
    index=False
)

(OUTPUT / "official_answers.md").write_text(
    "\n".join(markdown),
    encoding="utf-8"
)

# Save all SQL queries in one file

all_sql = []

for number, (question, sql) in questions.items():

    portable_sql = sql.strip().replace(
        raw_path,
        "data/orders.csv"
    ).replace(
        audit_path,
        "reports/data_quality_report.csv"
    )

    all_sql.append(
        f"-- {number}: {question}\n"
        f"{portable_sql};\n"
    )

(OUTPUT / "all_official_queries.sql").write_text(
    "\n".join(all_sql),
    encoding="utf-8"
)

con.close()

print("\n" + "=" * 70)
print("ALL 12 OFFICIAL QUESTIONS COMPLETED")
print("=" * 70)

print("Total questions answered:", len(answers))
print("Reports saved in reports/official_questions/")
