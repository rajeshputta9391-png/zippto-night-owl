SELECT
            COUNT(*) AS total_orders,
            COUNT(*) FILTER (
                WHERE hour < 4
            ) AS night_orders,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE hour < 4
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS night_order_share_pct
        FROM order_economics
        WHERE date >= DATE '2026-09-28';