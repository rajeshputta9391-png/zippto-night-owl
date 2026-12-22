SELECT
            hour_band,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS aov,
            ROUND(AVG(total_cost), 2) AS cost_per_order,
            ROUND(AVG(contribution_margin), 2) AS margin_per_order
        FROM order_economics
        WHERE week BETWEEN 9 AND 16
        GROUP BY hour_band
        ORDER BY margin_per_order DESC