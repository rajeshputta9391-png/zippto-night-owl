WITH store_margin AS (
            SELECT
                city,
                store_id,
                SUM(contribution_margin) AS total_margin
            FROM order_economics
            WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16

            GROUP BY city, store_id
        )
        SELECT
            RANK() OVER (
                ORDER BY total_margin ASC
            ) AS review_priority,
            city,
            store_id,
            ROUND(total_margin, 2) AS total_margin,
            CASE
                WHEN total_margin < 0 THEN 'Review'
                ELSE 'Positive contribution'
            END AS recommendation
        FROM store_margin
        ORDER BY review_priority