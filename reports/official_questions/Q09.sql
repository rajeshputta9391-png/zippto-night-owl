SELECT
            
    CASE
        WHEN hour < 4 THEN 'Night'
        ELSE 'Day'
    END
 AS order_period,
            COUNT(*) AS delivered_orders,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(-SUM(refund_amount), 2)
                AS refunded_gmv,

            ROUND(
                100.0 * (-SUM(refund_amount))
                / NULLIF(SUM(gmv), 0),
                2
            ) AS refund_rate_pct

        FROM order_economics
        WHERE date >= DATE '2026-09-28'
        GROUP BY order_period
        ORDER BY order_period;