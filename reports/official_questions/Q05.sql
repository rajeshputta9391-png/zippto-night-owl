SELECT
            
    CASE
        WHEN hour < 4 THEN 'Night'
        ELSE 'Day'
    END
 AS order_period,
            COUNT(*) AS delivered_orders,

            COUNT(*) FILTER (
                WHERE delivered_minutes
                    <= promised_minutes
            ) AS on_time_orders,

            COUNT(*) FILTER (
                WHERE delivered_minutes IS NULL
                   OR promised_minutes IS NULL
            ) AS missing_delivery_times,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE delivered_minutes
                        <= promised_minutes
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS on_time_pct

        FROM order_economics
        WHERE date >= DATE '2026-09-28'
        GROUP BY order_period
        ORDER BY order_period;