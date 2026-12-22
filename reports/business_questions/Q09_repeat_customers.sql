WITH customer_orders AS (
            SELECT
                experiment_group,
                customer_id,
                COUNT(*) AS order_count
            FROM order_economics
            WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16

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