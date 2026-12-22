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
        WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16

        GROUP BY city
        ORDER BY on_time_percentage DESC