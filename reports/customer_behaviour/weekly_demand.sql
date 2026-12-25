SELECT
    CAST(
        FLOOR(
            DATE_DIFF(
                'day',
                DATE '2026-08-03',
                date
            ) / 7
        ) + 1 AS INTEGER
    ) AS week,

    CASE
        WHEN date < DATE '2026-09-28'
        THEN 'Pre-launch'
        ELSE 'Post-launch'
    END AS period,

    COUNT(*) FILTER (
        WHERE hour >= 4
    ) AS day_orders,

    COUNT(*) FILTER (
        WHERE hour < 4
    ) AS night_orders,

    COUNT(*) AS total_orders

FROM order_economics

WHERE date >= DATE '2026-08-03'
  AND date < DATE '2026-11-23'

GROUP BY 1, 2

ORDER BY week;