SELECT
            RANK() OVER (
                ORDER BY SUM(net_gmv) DESC
            ) AS city_rank,
            city,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(-SUM(refund_amount), 2)
                AS refunded_gmv,
            ROUND(SUM(net_gmv), 2) AS net_gmv
        FROM order_economics
        WHERE date >= DATE '2026-09-28'
        GROUP BY city
        ORDER BY city_rank;