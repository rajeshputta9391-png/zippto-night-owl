WITH order_summary AS (
    SELECT
        customer_id,

        COUNT(*) FILTER (
            WHERE date < DATE '2026-09-28'
            AND hour >= 4
        ) AS pre_day_orders,

        COUNT(*) FILTER (
            WHERE date >= DATE '2026-09-28'
            AND hour >= 4
        ) AS post_day_orders,

        COUNT(*) FILTER (
            WHERE date >= DATE '2026-09-28'
            AND hour < 4
        ) AS post_night_orders,

        COALESCE(SUM(gmv) FILTER (
            WHERE date < DATE '2026-09-28'
            AND hour >= 4
        ), 0) AS pre_day_gmv,

        COALESCE(SUM(gmv) FILTER (
            WHERE date >= DATE '2026-09-28'
            AND hour >= 4
        ), 0) AS post_day_gmv,

        COALESCE(SUM(gmv) FILTER (
            WHERE date >= DATE '2026-09-28'
            AND hour < 4
        ), 0) AS post_night_gmv

    FROM order_economics

    WHERE date >= DATE '2026-08-03'
      AND date < DATE '2026-11-23'

    GROUP BY customer_id
)

SELECT
    c.customer_id,
    c.city,

    COALESCE(o.pre_day_orders, 0)
        AS pre_day_orders,

    COALESCE(o.post_day_orders, 0)
        AS post_day_orders,

    COALESCE(o.post_night_orders, 0)
        AS post_night_orders,

    COALESCE(o.pre_day_gmv, 0)
        AS pre_day_gmv,

    COALESCE(o.post_day_gmv, 0)
        AS post_day_gmv,

    COALESCE(o.post_night_gmv, 0)
        AS post_night_gmv

FROM customers c

LEFT JOIN order_summary o
    ON c.customer_id = o.customer_id

WHERE CAST(c.signup_date AS DATE)
    <= DATE '2026-08-03';