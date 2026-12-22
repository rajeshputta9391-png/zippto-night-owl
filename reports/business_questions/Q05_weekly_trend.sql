SELECT
            week,
            COUNT(*) AS orders,
            ROUND(SUM(gmv), 2) AS gmv,
            ROUND(SUM(contribution_margin), 2) AS total_margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16

        GROUP BY week
        ORDER BY week