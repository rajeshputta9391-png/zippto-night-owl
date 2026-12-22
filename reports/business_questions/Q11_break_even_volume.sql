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
            WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16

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