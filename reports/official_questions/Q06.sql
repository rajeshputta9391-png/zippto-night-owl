WITH fixed_cost AS (
            SELECT
                COUNT(*) * 56 * 2300.0
                    AS total_night_fixed_cost
            FROM stores
            WHERE night_enabled = TRUE
        ),

        economics AS (
            SELECT
                
    CASE
        WHEN hour < 4 THEN 'Night'
        ELSE 'Day'
    END
 AS order_period,
                COUNT(*) AS orders,
                SUM(net_revenue) AS net_revenue,
                SUM(rider_cost) AS rider_cost,
                SUM(packaging_cost) AS packaging_cost
            FROM order_economics
            WHERE date >= DATE '2026-09-28'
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
        ORDER BY order_period;