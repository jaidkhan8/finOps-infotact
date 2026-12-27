import json
from pathlib import Path
import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = REPO_ROOT / "data" / "processed" / "finops_olap.duckdb"
OUT_PATH = REPO_ROOT / "dashboard" / "finops_dashboard_data.json"


def main() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    unit_econ = con.execute(
        """
        select
            cast(charge_date as varchar) as charge_date,
            daily_active_users,
            premium_active_users,
            api_calls,
            database_cost,
            compute_cost,
            total_effective_cost,
            db_cost_per_dau,
            compute_cost_per_dau,
            total_shared_cost_per_dau
        from main.mart_unit_economics_allocation
        order by charge_date
        """
    ).fetchdf()

    anomalies = con.execute(
        """
        select
            cast(usage_date as varchar) as usage_date,
            cost_per_dau,
            rolling_7d_avg_cost_per_dau,
            z_score,
            is_anomaly,
            anomaly_direction
        from main.mart_cost_per_dau_anomalies
        order by usage_date
        """
    ).fetchdf()

    payload = {
        "unit_economics": json.loads(unit_econ.to_json(orient="records")),
        "anomalies": json.loads(anomalies.to_json(orient="records")),
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Exported {len(payload['unit_economics'])} unit economics rows -> {OUT_PATH}")


if __name__ == "__main__":
    main()
