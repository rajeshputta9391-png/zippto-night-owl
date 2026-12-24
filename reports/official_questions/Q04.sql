SELECT
            
    CASE
        WHEN hour < 4 THEN 'Night'
        ELSE 'Day'
    END
 AS order_period,
            COUNT(*) AS orders,
            ROUND(SUM(gmv), 2) AS total_gmv,
            ROUND(AVG(gmv), 2) AS aov
        FROM order_economics
        WHERE date >= DATE '2026-09-28'
        GROUP BY order_period
        ORDER BY order_period;