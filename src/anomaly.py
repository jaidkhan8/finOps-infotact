import argparse
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"


def _load_parquet_if_exists(file_path: Path) -> pd.DataFrame:
  if not file_path.exists():
    raise FileNotFoundError(
        f"Required input file not found: {file_path}. Run upstream scripts"
        " first."
    )
  return pd.read_parquet(file_path)


def detect_cost_anomalies(window: int = 7, z_threshold: float = 1.5) -> None:
  if window < 3:
    raise ValueError("window must be at least 3.")
  if z_threshold <= 0:
    raise ValueError("z_threshold must be greater than 0.")

  costs_df = _load_parquet_if_exists(
      PROC_DIR / "normalized_cloud_costs.parquet"
  )
  dau_df = _load_parquet_if_exists(PROC_DIR / "daily_active_users.parquet")

  daily_cost = (
      costs_df.groupby("usage_date", as_index=False)["billed_cost"]
      .sum()
      .rename(columns={"billed_cost": "total_daily_cost"})
      .sort_values("usage_date")
  )

  merged = pd.merge(daily_cost, dau_df, on="usage_date", how="left")
  merged["cost_per_dau"] = (
      merged["total_daily_cost"] / merged["daily_active_users"]
  ).round(4)

  rolling_mean = (
      merged["total_daily_cost"]
      .shift(1)
      .rolling(window=window, min_periods=3)
      .mean()
  )
  rolling_std = (
      merged["total_daily_cost"]
      .shift(1)
      .rolling(window=window, min_periods=3)
      .std()
      .replace(0, np.nan)
  )

  merged["z_score"] = (
      (merged["total_daily_cost"] - rolling_mean) / rolling_std
  ).round(2)
  merged["is_anomaly"] = merged["z_score"].fillna(0) >= z_threshold

  out_path = PROC_DIR / "cost_anomalies.parquet"
  merged.to_parquet(out_path, index=False)

  flagged = merged[merged["is_anomaly"]]
  print(f"Saved {len(merged)} daily unit-economics rows -> {out_path}")
  print(f"Anomalies detected: {len(flagged)}")
  if not flagged.empty:
    print(
        flagged[[
            "usage_date",
            "total_daily_cost",
            "daily_active_users",
            "cost_per_dau",
            "z_score",
        ]].to_string(index=False)
    )


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(
      description="Detect daily cloud cost anomalies and unit economics."
  )
  parser.add_argument(
      "--window",
      type=int,
      default=7,
      help="Rolling window size in days (default: 7).",
  )
  parser.add_argument(
      "--threshold",
      type=float,
      default=1.5,
      help="Z-score threshold for flagging anomalies (default: 1.5).",
  )
  return parser.parse_args()


if __name__ == "__main__":
  args = parse_args()
  detect_cost_anomalies(window=args.window, z_threshold=args.threshold)