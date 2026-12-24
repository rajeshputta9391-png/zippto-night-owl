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