SELECT
            city,
            store_id,
            COUNT(*) AS orders,
            ROUND(SUM(store_cost), 2) AS fixed_cost,
            ROUND(SUM(contribution_margin), 2) AS total_margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16

        GROUP BY city, store_id
        ORDER BY total_margin DESC