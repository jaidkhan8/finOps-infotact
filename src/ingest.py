from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)


def generate_mock_data(num_days: int = 30, seed: int = 42) -> None:
  rng = np.random.default_rng(seed)
  dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=num_days)

  aws_rows = []
  azure_rows = []
  dau_rows = []

  for idx, dt in enumerate(dates):
    date_str = dt.strftime("%Y-%m-%d")
    base_users = int(1200 + idx * 15 + rng.integers(-40, 50))
    premium_users = int(base_users * rng.uniform(0.22, 0.28))
    spike_multiplier = 1.65 if idx >= num_days - 3 else 1.0

    dau_rows.append({
        "usage_date": date_str,
        "daily_active_users": base_users,
        "premium_active_users": premium_users,
        "api_calls": int(base_users * rng.uniform(18, 28)),
    })

    for acct in ["111122223333", "444455556666"]:
      for svc, base_cost in [
          ("AmazonEC2", 420.0),
          ("AmazonRDS", 210.0),
          ("AmazonS3", 65.0),
      ]:
        cost = round(
            float(base_cost * rng.uniform(0.85, 1.15) * spike_multiplier), 2
        )
        aws_rows.append({
            "lineItem/UsageStartDate": f"{date_str}T00:00:00Z",
            "lineItem/UsageAccountId": acct,
            "product/ProductName": svc,
            "lineItem/UnblendedCost": cost,
            "lineItem/CurrencyCode": "USD",
        })

    for sub in ["sub-prod-01", "sub-analytics-02"]:
      for svc, base_cost in [
          ("Virtual Machines", 380.0),
          ("Azure SQL Database", 190.0),
          ("Storage", 55.0),
      ]:
        cost = round(float(base_cost * rng.uniform(0.85, 1.15)), 2)
        azure_rows.append({
            "Date": date_str,
            "SubscriptionId": sub,
            "ServiceName": svc,
            "CostInBillingCurrency": cost,
            "Currency": "USD",
        })

  aws_df = pd.DataFrame(aws_rows)
  azure_df = pd.DataFrame(azure_rows)
  dau_df = pd.DataFrame(dau_rows)

  aws_df.to_csv(RAW_DIR / "aws_cur_mock.csv", index=False)
  azure_df.to_csv(RAW_DIR / "azure_billing_mock.csv", index=False)
  dau_df.to_csv(RAW_DIR / "daily_active_users.csv", index=False)

  aws_df.to_parquet(PROC_DIR / "aws_cur_mock.parquet", index=False)
  azure_df.to_parquet(PROC_DIR / "azure_billing_mock.parquet", index=False)
  dau_df.to_parquet(PROC_DIR / "daily_active_users.parquet", index=False)

  print("Mock datasets generated in data/raw and data/processed.")

import argparse
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)


def generate_mock_data(num_days: int = 30, seed: int = 42) -> None:
  if num_days <= 0:
    raise ValueError("num_days must be greater than 0.")

  rng = np.random.default_rng(seed)
  dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=num_days)

  aws_rows = []
  azure_rows = []
  dau_rows = []

  for idx, dt in enumerate(dates):
    date_str = dt.strftime("%Y-%m-%d")
    base_users = int(1200 + idx * 15 + rng.integers(-40, 50))
    premium_users = int(base_users * rng.uniform(0.22, 0.28))
    spike_multiplier = 1.65 if idx >= num_days - 3 else 1.0

    dau_rows.append({
        "usage_date": date_str,
        "daily_active_users": base_users,
        "premium_active_users": premium_users,
        "api_calls": int(base_users * rng.uniform(18, 28)),
    })

    for acct in ["111122223333", "444455556666"]:
      for svc, base_cost in [
          ("AmazonEC2", 420.0),
          ("AmazonRDS", 210.0),
          ("AmazonS3", 65.0),
      ]:
        cost = round(
            float(base_cost * rng.uniform(0.85, 1.15) * spike_multiplier), 2
        )
        aws_rows.append({
            "lineItem/UsageStartDate": f"{date_str}T00:00:00Z",
            "lineItem/UsageAccountId": acct,
            "product/ProductName": svc,
            "lineItem/UnblendedCost": cost,
            "lineItem/CurrencyCode": "USD",
        })

    for sub in ["sub-prod-01", "sub-analytics-02"]:
      for svc, base_cost in [
          ("Virtual Machines", 380.0),
          ("Azure SQL Database", 190.0),
          ("Storage", 55.0),
      ]:
        cost = round(float(base_cost * rng.uniform(0.85, 1.15)), 2)
        azure_rows.append({
            "Date": date_str,
            "SubscriptionId": sub,
            "ServiceName": svc,
            "CostInBillingCurrency": cost,
            "Currency": "USD",
        })

  aws_df = pd.DataFrame(aws_rows)
  azure_df = pd.DataFrame(azure_rows)
  dau_df = pd.DataFrame(dau_rows)

  aws_df.to_csv(RAW_DIR / "aws_cur_mock.csv", index=False)
  azure_df.to_csv(RAW_DIR / "azure_billing_mock.csv", index=False)
  dau_df.to_csv(RAW_DIR / "daily_active_users.csv", index=False)

  aws_df.to_parquet(PROC_DIR / "aws_cur_mock.parquet", index=False)
  azure_df.to_parquet(PROC_DIR / "azure_billing_mock.parquet", index=False)
  dau_df.to_parquet(PROC_DIR / "daily_active_users.parquet", index=False)

  print(
      f"Mock datasets ({num_days} days) generated in data/raw and"
      " data/processed "
      f"(AWS: {len(aws_df)} rows, Azure: {len(azure_df)} rows,"
      f" DAU: {len(dau_df)} rows)."
  )


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(
      description="Generate mock FinOps cloud cost and DAU datasets."
  )
  parser.add_argument(
      "--days",
      type=int,
      default=30,
      help="Number of days of mock data to generate (default: 30).",
  )
  parser.add_argument(
      "--seed",
      type=int,
      default=42,
      help="Random seed for reproducible data generation (default: 42).",
  )
  return parser.parse_args()


if __name__ == "__main__":
  args = parse_args()
  generate_mock_data(num_days=args.days, seed=args.seed)