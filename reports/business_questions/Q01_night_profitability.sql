SELECT
            COUNT(*) AS total_orders,
            ROUND(SUM(gmv), 2) AS gmv,
            ROUND(SUM(net_revenue), 2) AS revenue,
            ROUND(SUM(total_cost), 2) AS total_cost,
            ROUND(SUM(contribution_margin), 2) AS margin,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16