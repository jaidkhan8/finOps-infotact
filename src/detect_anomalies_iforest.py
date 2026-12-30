import json
import os
from pathlib import Path
from urllib import request
import duckdb
from sklearn.ensemble import IsolationForest

REPO_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = REPO_ROOT / "data" / "processed" / "finops_olap.duckdb"
OUT_PATH = REPO_ROOT / "dashboard" / "iforest_anomalies.json"


def send_webhook(webhook_url: str, payload: dict) -> None:
    req = request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=10) as resp:
        print(f"Webhook sent -> status {resp.status}")


def main() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute(
        """
        select
            cast(charge_date as varchar) as charge_date,
            coalesce(database_cost, 0.0) as database_cost,
            coalesce(compute_cost, 0.0) as compute_cost,
            coalesce(total_effective_cost, 0.0) as total_effective_cost,
            coalesce(total_shared_cost_per_dau, 0.0) as total_shared_cost_per_dau
        from main.mart_unit_economics_allocation
        order by charge_date
        """
    ).fetchdf()

    features = df[["database_cost", "compute_cost", "total_effective_cost", "total_shared_cost_per_dau"]]
    model = IsolationForest(n_estimators=100, contamination=0.1, random_state=42)
    preds = model.fit_predict(features)
    scores = model.decision_function(features)

    df["is_anomaly"] = preds == -1
    df["anomaly_score"] = [round(float(s), 4) for s in scores]

    anomalies = df[df["is_anomaly"]].to_dict(orient="records")
    result = {
        "total_rows": len(df),
        "anomaly_count": len(anomalies),
        "anomalies": anomalies,
    }
    OUT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Detected {len(anomalies)}/{len(df)} anomalies -> {OUT_PATH}")

    webhook_url = os.getenv("FINOPS_WEBHOOK_URL", "").strip()
    if anomalies and webhook_url:
        send_webhook(webhook_url, {"text": f"FinOps IsolationForest alert: {len(anomalies)} anomalies detected", "anomalies": anomalies})
    elif anomalies:
        print("FINOPS_WEBHOOK_URL not set; skipping live webhook POST (dry-run ok).")


if __name__ == "__main__":
    main()
