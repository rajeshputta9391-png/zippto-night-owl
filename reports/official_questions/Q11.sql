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