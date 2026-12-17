from pathlib import Path
import duckdb

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
DB_PATH = PROC_DIR / "finops_olap.duckdb"


def run_olap_queries() -> None:
  costs_path = PROC_DIR / "normalized_cloud_costs.parquet"
  dau_path = PROC_DIR / "daily_active_users.parquet"

  if not costs_path.exists():
    raise FileNotFoundError(
        f"Missing {costs_path}. Run src/normalize_focus.py first."
    )
  if not dau_path.exists():
    raise FileNotFoundError(
        f"Missing {dau_path}. Run src/ingest.py first."
    )

  con = duckdb.connect(str(DB_PATH))
  try:
    con.execute(f"""
            CREATE OR REPLACE TABLE fact_cloud_costs AS
            SELECT * FROM read_parquet('{costs_path.as_posix()}');
        """)
    con.execute(f"""
            CREATE OR REPLACE TABLE dim_daily_users AS
            SELECT * FROM read_parquet('{dau_path.as_posix()}');
        """)

    provider_summary = con.execute("""
            SELECT
                cloud_provider,
                COUNT(*) AS line_items,
                ROUND(SUM(billed_cost), 2) AS total_cost
            FROM fact_cloud_costs
            GROUP BY cloud_provider
            ORDER BY total_cost DESC
        """).fetchdf()

    top_services = con.execute("""
            SELECT
                cloud_provider,
                service_name,
                ROUND(SUM(billed_cost), 2) AS service_cost
            FROM fact_cloud_costs
            GROUP BY cloud_provider, service_name
            ORDER BY service_cost DESC
            LIMIT 5
        """).fetchdf()

    print(f"Loaded DuckDB analytical tables -> {DB_PATH}")
    print("\n--- Provider Aggregation (OLAP) ---")
    print(provider_summary.to_string(index=False))
    print("\n--- Top 5 Services by Cost ---")
    print(top_services.to_string(index=False))
  finally:
    con.close()


if __name__ == "__main__":
  run_olap_queries()