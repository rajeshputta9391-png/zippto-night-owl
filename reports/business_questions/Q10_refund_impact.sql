SELECT
            city,
            COUNT(*) AS orders,
            SUM(
                CASE WHEN refund_amount < 0 THEN 1 ELSE 0 END
            ) AS refunded_orders,
            ROUND(-SUM(refund_amount), 2) AS refunded_gmv,
            ROUND(-SUM(refund_adjustment), 2) AS revenue_lost
        FROM order_economics
        WHERE 
    period = 'Post-launch'
    AND hour < 4
    AND week BETWEEN 9 AND 16

        GROUP BY city
        ORDER BY revenue_lost DESC