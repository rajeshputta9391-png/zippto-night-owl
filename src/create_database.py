
import duckdb
from pathlib import Path

Path("data/processed").mkdir(
    parents=True, exist_ok=True
)

con = duckdb.connect(
    "data/processed/zippto.duckdb"
)

files = {
    "orders": "data/processed/cleaned_orders.csv",
    "order_economics": "data/processed/order_economics.csv",
    "customers": "data/customers.csv",
    "stores": "data/stores.csv",
    "riders": "data/riders.csv",
    "experiment": "data/experiment_assignment.csv",
    "rider_costs": "data/cost_rider_by_hour.csv"
}

for table, path in files.items():

    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT *
        FROM read_csv_auto('{path}')
    """)

    count = con.execute(f"""
        SELECT COUNT(*) FROM {table}
    """).fetchone()[0]

    print(table, ":", count, "rows")

print("\nDatabase tables:")

print(con.execute("SHOW TABLES").df())

print("\nSample economics data:")

print(con.execute("""
    SELECT
        order_id,
        city,
        gmv,
        net_revenue,
        total_cost,
        contribution_margin
    FROM order_economics
    LIMIT 5
""").df())

con.close()

print("\nDatabase created successfully!")
