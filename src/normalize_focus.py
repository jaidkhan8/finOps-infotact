import argparse
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"

SERVICE_CATEGORY_MAP = {
    "AmazonEC2": "Compute",
    "Virtual Machines": "Compute",
    "AmazonRDS": "Databases",
    "Azure SQL Database": "Databases",
    "AmazonS3": "Storage",
    "Blob Storage": "Storage",
}


def _pick_series(df: pd.DataFrame, candidates: list[str], default_value) -> pd.Series:
  for col in candidates:
    if col in df.columns:
      return df[col]
  return pd.Series([default_value] * len(df), index=df.index)


def map_aws_to_focus(df: pd.DataFrame) -> pd.DataFrame:
  """Map AWS CUR / mock billing columns to strict FOCUS 1.0 schema."""
  account = _pick_series(
      df, ["lineItem/UsageAccountId", "account_id"], "aws-default-account"
  ).astype(str)
  charge_start = pd.to_datetime(
      _pick_series(df, ["lineItem/UsageStartDate", "usage_date"], pd.NaT),
      errors="coerce",
  ).dt.strftime("%Y-%m-%d")
  service_name = _pick_series(
      df, ["product/ProductName", "service_name"], "Unknown"
  ).astype(str)
  region_id = _pick_series(
      df, ["product/region", "region"], "us-east-1"
  ).astype(str)
  currency = _pick_series(df, ["lineItem/CurrencyCode"], "USD").astype(str)

  effective_cost = pd.to_numeric(
      _pick_series(df, ["lineItem/UnblendedCost", "cost"], 0.0),
      errors="coerce",
  ).fillna(0.0)
  billed_cost = pd.to_numeric(
      _pick_series(df, ["lineItem/UnblendedCost", "cost"], effective_cost),
      errors="coerce",
  ).fillna(0.0)

  return pd.DataFrame({
      "ProviderName": "AWS",
      "BillingAccountId": account,
      "ChargePeriodStart": charge_start,
      "ServiceName": service_name,
      "ServiceCategory": service_name.map(SERVICE_CATEGORY_MAP).fillna("Other"),
      "RegionId": region_id,
      "BillingCurrency": currency,
      "BilledCost": billed_cost.round(4),
      "EffectiveCost": effective_cost.round(4),
  })


def map_azure_to_focus(df: pd.DataFrame) -> pd.DataFrame:
  """Map Azure billing / mock columns to strict FOCUS 1.0 schema."""
  account = _pick_series(
      df, ["SubscriptionId", "account_id"], "azure-default-account"
  ).astype(str)
  charge_start = pd.to_datetime(
      _pick_series(df, ["Date", "usage_date"], pd.NaT),
      errors="coerce",
  ).dt.strftime("%Y-%m-%d")
  service_name = _pick_series(
      df, ["MeterCategory", "service_name"], "Unknown"
  ).astype(str)
  region_id = _pick_series(
      df, ["ResourceLocation", "region"], "eastus"
  ).astype(str)
  currency = _pick_series(df, ["BillingCurrencyCode"], "USD").astype(str)

  effective_cost = pd.to_numeric(
      _pick_series(df, ["CostInBillingCurrency", "cost"], 0.0),
      errors="coerce",
  ).fillna(0.0)
  billed_cost = pd.to_numeric(
      _pick_series(df, ["CostInBillingCurrency", "cost"], effective_cost),
      errors="coerce",
  ).fillna(0.0)

  return pd.DataFrame({
      "ProviderName": "Azure",
      "BillingAccountId": account,
      "ChargePeriodStart": charge_start,
      "ServiceName": service_name,
      "ServiceCategory": service_name.map(SERVICE_CATEGORY_MAP).fillna("Other"),
      "RegionId": region_id,
      "BillingCurrency": currency,
      "BilledCost": billed_cost.round(4),
      "EffectiveCost": effective_cost.round(4),
  })


def main() -> None:
  parser = argparse.ArgumentParser(
      description="Normalize AWS & Azure billing to strict FOCUS 1.0"
  )
  parser.add_argument(
      "--aws", default=str(PROC_DIR / "aws_cur_mock.parquet")
  )
  parser.add_argument(
      "--azure", default=str(PROC_DIR / "azure_billing_mock.parquet")
  )
  parser.add_argument(
      "--out", default=str(PROC_DIR / "normalized_cloud_costs.parquet")
  )
  args = parser.parse_args()

  aws_path = Path(args.aws)
  azure_path = Path(args.azure)
  if not aws_path.exists() or not azure_path.exists():
    raise FileNotFoundError(
        "Missing processed AWS/Azure parquet files. Run src/ingest.py first."
    )

  aws_focus = map_aws_to_focus(pd.read_parquet(aws_path))
  azure_focus = map_azure_to_focus(pd.read_parquet(azure_path))
  unified = pd.concat([aws_focus, azure_focus], ignore_index=True)

  required_cols = [
      "ProviderName",
      "BillingAccountId",
      "ChargePeriodStart",
      "ServiceName",
      "ServiceCategory",
      "RegionId",
      "BillingCurrency",
      "BilledCost",
      "EffectiveCost",
  ]
  missing = [c for c in required_cols if c not in unified.columns]
  if missing:
    raise ValueError(f"Missing FOCUS columns: {missing}")

  out_path = Path(args.out)
  out_path.parent.mkdir(parents=True, exist_ok=True)
  unified.to_parquet(out_path, index=False)

  print(f"Normalized {len(unified)} rows -> {out_path}")
  print("\n--- FOCUS EffectiveCost Summary ---")
  print(
      unified.groupby(
          ["ProviderName", "ServiceCategory"], as_index=False
      )[["BilledCost", "EffectiveCost"]]
      .sum()
      .round(2)
      .to_string(index=False)
  )


if __name__ == "__main__":
  main()