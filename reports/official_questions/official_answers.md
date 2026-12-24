# Zippto Night Owl

## Official 12 Business Questions

Night: 00:00 to 04:00 IST (end exclusive).
Day: All remaining hours.
Launch date: 28 September 2026.
Population: Cleaned delivered orders.

### Q01. Delivered orders after cleaning

```text
 delivered_orders
           316981
```

**SQL Query**

```sql
SELECT
            COUNT(*) AS delivered_orders
        FROM order_economics;
```

### Q02. Net GMV by city since launch, ranked

```text
 city_rank      city   gross_gmv  refunded_gmv     net_gmv
         1 Bengaluru 32768928.70     645156.96 32123771.74
         2    Mumbai 29750190.00     586162.51 29164027.49
         3  Gurugram 17351666.92     334294.26 17017372.66
         4 Hyderabad 17133019.82     317167.30 16815852.52
```

**SQL Query**

```sql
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
```

### Q03. Share of night orders since launch

```text
 total_orders  night_orders  night_order_share_pct
       173726         29343                  16.89
```

**SQL Query**

```sql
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
```

### Q04. Average order value of night and day orders

```text
order_period  orders   total_gmv    aov
         Day  144383 83063651.18 575.30
       Night   29343 13940154.26 475.08
```

**SQL Query**

```sql
SELECT
            
    CASE
        WHEN hour < 4 THEN 'Night'
        ELSE 'Day'
    END
 AS order_period,
            COUNT(*) AS orders,
            ROUND(SUM(gmv), 2) AS total_gmv,
            ROUND(AVG(gmv), 2) AS aov
        FROM order_economics
        WHERE date >= DATE '2026-09-28'
        GROUP BY order_period
        ORDER BY order_period;
```

### Q05. On-time delivery percentage for night and day

```text
order_period  delivered_orders  on_time_orders  missing_delivery_times  on_time_pct
         Day            144383           96136                       0        66.58
       Night             29343           23566                       0        80.31
```

**SQL Query**

```sql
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
```

### Q06. Contribution margin per order for night and day

```text
order_period  orders  net_revenue  rider_cost  packaging_cost  store_cost  total_margin  margin_per_order
         Day  144383  19736432.55   5026270.0       1010681.0         0.0   13699481.55             94.88
       Night   29343   3253201.95   1701894.0        205401.0   2060800.0    -714893.05            -24.36
```

**SQL Query**

```sql
WITH fixed_cost AS (
            SELECT
                COUNT(*) * 56 * 2300.0
                    AS total_night_fixed_cost
            FROM stores
            WHERE night_enabled = TRUE
        ),

        economics AS (
            SELECT
                
    CASE
        WHEN hour < 4 THEN 'Night'
        ELSE 'Day'
    END
 AS order_period,
                COUNT(*) AS orders,
                SUM(net_revenue) AS net_revenue,
                SUM(rider_cost) AS rider_cost,
                SUM(packaging_cost) AS packaging_cost
            FROM order_economics
            WHERE date >= DATE '2026-09-28'
            GROUP BY order_period
        ),

        calculated AS (
            SELECT
                economics.*,
                CASE
                    WHEN order_period = 'Night'
                    THEN total_night_fixed_cost
                    ELSE 0
                END AS store_cost
            FROM economics
            CROSS JOIN fixed_cost
        )

        SELECT
            order_period,
            orders,
            ROUND(net_revenue, 2) AS net_revenue,
            ROUND(rider_cost, 2) AS rider_cost,
            ROUND(packaging_cost, 2) AS packaging_cost,
            ROUND(store_cost, 2) AS store_cost,

            ROUND(
                net_revenue - rider_cost
                - packaging_cost - store_cost,
                2
            ) AS total_margin,

            ROUND(
                (
                    net_revenue - rider_cost
                    - packaging_cost - store_cost
                ) / NULLIF(orders, 0),
                2
            ) AS margin_per_order

        FROM calculated
        ORDER BY order_period;
```

### Q07. City with the most negative night margin per order

```text
     city  night_orders  total_margin  margin_per_order
Hyderabad          5061    -276700.42            -54.67
```

**SQL Query**

```sql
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
```

### Q08. Night customer repeat rate

```text
 night_customers  repeat_customers  repeat_rate_pct
            8968              7687            85.72
```

**SQL Query**

```sql
WITH customer_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM order_economics
            WHERE date >= DATE '2026-09-28' AND hour < 4
            GROUP BY customer_id
        )

        SELECT
            COUNT(*) AS night_customers,

            COUNT(*) FILTER (
                WHERE night_orders >= 2
            ) AS repeat_customers,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE night_orders >= 2
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS repeat_rate_pct

        FROM customer_orders;
```

### Q09. Refunded GMV percentage for night and day

```text
order_period  delivered_orders   gross_gmv  refunded_gmv  refund_rate_pct
         Day            144383 83063651.18    1503782.75             1.81
       Night             29343 13940154.26     378998.28             2.72
```

**SQL Query**

```sql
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
```

### Q10. Duplicate order rows removed

```text
 exact_duplicates  cross_system_duplicates  total_duplicate_rows_removed
           1133.0                   2569.0                        3702.0
```

**SQL Query**

```sql
SELECT
            SUM(
                CASE
                    WHEN issue = 'Exact duplicate rows'
                    THEN rows_affected
                    ELSE 0
                END
            ) AS exact_duplicates,

            SUM(
                CASE
                    WHEN issue =
                        'Cross-system duplicate orders'
                    THEN rows_affected
                    ELSE 0
                END
            ) AS cross_system_duplicates,

            SUM(rows_affected)
                AS total_duplicate_rows_removed

        FROM read_csv_auto('reports/data_quality_report.csv')

        WHERE issue IN (
            'Exact duplicate rows',
            'Cross-system duplicate orders'
        );
```

### Q11. Raw rows with UTC timestamps

```text
 total_raw_rows  utc_timestamp_rows
         340249              102224
```

**SQL Query**

```sql
SELECT
            COUNT(*) AS total_raw_rows,

            COUNT(*) FILTER (
                WHERE RIGHT(
                    TRIM(created_at), 1
                ) = 'Z'
            ) AS utc_timestamp_rows

        FROM read_csv_auto(
            'data/orders.csv',
            all_varchar = TRUE
        );
```

### Q12. Experiment night orders per assigned user and lift

```text
 control_users  free_delivery_users  control_orders_per_user  free_delivery_orders_per_user  lift_pct
         20902                21098                 0.650129                       0.746706     14.85
```

**SQL Query**

```sql
WITH customer_night_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM order_economics
            WHERE date >= DATE '2026-09-28' AND hour < 4
            GROUP BY customer_id
        ),

        group_metrics AS (
            SELECT
                e.experiment_group,

                COUNT(*) AS assigned_users,

                SUM(
                    COALESCE(n.night_orders, 0)
                ) AS total_night_orders,

                AVG(
                    COALESCE(n.night_orders, 0)
                ) AS orders_per_user

            FROM experiment e

            LEFT JOIN customer_night_orders n
                ON e.customer_id = n.customer_id

            GROUP BY e.experiment_group
        )

        SELECT
            MAX(
                CASE
                    WHEN experiment_group = 'control'
                    THEN assigned_users
                END
            ) AS control_users,

            MAX(
                CASE
                    WHEN experiment_group = 'free_delivery'
                    THEN assigned_users
                END
            ) AS free_delivery_users,

            ROUND(
                MAX(
                    CASE
                        WHEN experiment_group = 'control'
                        THEN orders_per_user
                    END
                ), 6
            ) AS control_orders_per_user,

            ROUND(
                MAX(
                    CASE
                        WHEN experiment_group = 'free_delivery'
                        THEN orders_per_user
                    END
                ), 6
            ) AS free_delivery_orders_per_user,

            ROUND(
                (
                    MAX(
                        CASE
                            WHEN experiment_group =
                                'free_delivery'
                            THEN orders_per_user
                        END
                    )
                    /
                    NULLIF(
                        MAX(
                            CASE
                                WHEN experiment_group =
                                    'control'
                                THEN orders_per_user
                            END
                        ), 0
                    ) - 1
                ) * 100,
                2
            ) AS lift_pct

        FROM group_metrics;
```
