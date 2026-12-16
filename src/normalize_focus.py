from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"


def _load_parquet_if_exists(file_path: Path) -> pd.DataFrame:
  if not file_path.exists():
    raise FileNotFoundError(
        f"Required input file not found: {file_path}. Run src/ingest.py first."
    )
  return pd.read_parquet(file_path)


def normalize_billing_data() -> None:
  aws_df = _load_parquet_if_exists(PROC_DIR / "aws_cur_mock.parquet")
  azure_df = _load_parquet_if_exists(PROC_DIR / "azure_billing_mock.parquet")

  aws_norm = pd.DataFrame({
      "usage_date": (
          pd.to_datetime(aws_df["lineItem/UsageStartDate"]).dt.strftime(
              "%Y-%m-%d"
          )
      ),
      "cloud_provider": "AWS",
      "account_or_sub_id": aws_df["lineItem/UsageAccountId"].astype(str),
      "service_name": aws_df["product/ProductName"].astype(str),
      "billed_cost": aws_df["lineItem/UnblendedCost"].astype(float),
      "currency": aws_df["lineItem/CurrencyCode"].astype(str),
  })

  azure_norm = pd.DataFrame({
      "usage_date": (
          pd.to_datetime(azure_df["Date"]).dt.strftime("%Y-%m-%d")
      ),
      "cloud_provider": "Azure",
      "account_or_sub_id": azure_df["SubscriptionId"].astype(str),
      "service_name": azure_df["ServiceName"].astype(str),
      "billed_cost": azure_df["CostInBillingCurrency"].astype(float),
      "currency": azure_df["Currency"].astype(str),
  })

  unified_df = pd.concat([aws_norm, azure_norm], ignore_index=True)
  output_path = PROC_DIR / "normalized_cloud_costs.parquet"
  unified_df.to_parquet(output_path, index=False)

  provider_counts = unified_df["cloud_provider"].value_counts().to_dict()
  total_cost = round(float(unified_df["billed_cost"].sum()), 2)
  print(
      f"Normalized {len(unified_df)} rows ({provider_counts}, total_cost="
      f"{total_cost}) -> {output_path}"
  )


if __name__ == "__main__":
  normalize_billing_data()