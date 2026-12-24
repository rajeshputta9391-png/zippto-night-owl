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