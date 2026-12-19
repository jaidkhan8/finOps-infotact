from pathlib import Path
import duckdb

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
DB_PATH = PROC_DIR / "finops_olap.duckdb"


def run_olap_queries() -> None:
    costs_path = PROC_DIR / "normalized_cloud_costs.parquet"
    dau_path = PROC_DIR / "daily_active_users.parquet"

    if not costs_path.exists():
        raise FileNotFoundError(f"Missing {costs_path}. Run src/normalize_focus.py first.")
    if not dau_path.exists():
        raise FileNotFoundError(f"Missing {dau_path}. Run src/ingest.py first.")

    con = duckdb.connect(str(DB_PATH))

    con.execute(f"""
        CREATE OR REPLACE VIEW focus_costs AS
        SELECT * FROM read_parquet('{costs_path.as_posix()}')
    """)
    con.execute(f"""
        CREATE OR REPLACE VIEW daily_active_users AS
        SELECT * FROM read_parquet('{dau_path.as_posix()}')
    """)

    provider_summary = con.execute("""
        SELECT
            ProviderName,
            ROUND(SUM(EffectiveCost), 2) AS total_effective_cost,
            ROUND(SUM(BilledCost), 2) AS total_billed_cost
        FROM focus_costs
        GROUP BY ProviderName
        ORDER BY total_effective_cost DESC
    """).fetchdf()

    category_summary = con.execute("""
        SELECT
            ProviderName,
            ServiceCategory,
            ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
        FROM focus_costs
        GROUP BY ProviderName, ServiceCategory
        ORDER BY total_effective_cost DESC
    """).fetchdf()

    account_summary = con.execute("""
        SELECT
            ProviderName,
            BillingAccountId,
            ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
        FROM focus_costs
        GROUP BY ProviderName, BillingAccountId
        ORDER BY total_effective_cost DESC
    """).fetchdf()

    print("\n--- Provider Summary ---")
    print(provider_summary.to_string(index=False))

    print("\n--- ServiceCategory Summary ---")
    print(category_summary.to_string(index=False))

    print("\n--- Account Summary ---")
    print(account_summary.to_string(index=False))

    con.close()


if __name__ == "__main__":
    run_olap_queries()