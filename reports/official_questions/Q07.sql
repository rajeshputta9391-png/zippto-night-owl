SELECT
            city,
            COUNT(*) AS night_orders,
            ROUND(SUM(contribution_margin), 2)
                AS total_margin,
            ROUND(AVG(contribution_margin), 2)
                AS margin_per_order
        FROM order_economics
        WHERE date >= DATE '2026-09-28' AND hour < 4
        GROUP BY city
        ORDER BY AVG(contribution_margin) ASC
        LIMIT 1;