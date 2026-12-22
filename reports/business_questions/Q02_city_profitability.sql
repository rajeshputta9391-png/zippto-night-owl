SELECT
            city,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS aov,
            ROUND(SUM(contribution_margin), 2) AS total_margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16

        GROUP BY city
        ORDER BY total_margin DESC