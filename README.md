# practice-infotact-sol

## FinOps Analytics Pipeline (finops_dbt)

FOCUS 1.0 compliant cloud cost normalization, daily unit economics (cost-per-DAU), and rolling Z-score anomaly detection built with Python, DuckDB, and dbt-duckdb.

### Tech Stack
- Database / Engine: DuckDB
- Transformation & Testing: dbt-duckdb (dbt v1.12.8)
- Schema Standard: FOCUS 1.0 (ProviderName, BillingAccountId, ServiceCategory, EffectiveCost, BilledCost, ChargePeriodStart)
- Runtime: Python 3.14

### Pipeline Models
- stg_focus_costs (view): Normalized FOCUS staging rows
- mart_daily_account_category_costs (table): 240 rows (81537.15 total) daily spend by provider, account, and category
- mart_daily_cost_per_dau (table): 30 rows joining daily spend with daily_active_users.parquet for cost_per_dau and cost_per_1k_api_calls
- mart_cost_per_dau_anomalies (table): 30 rows with 7-day rolling mean, standard deviation, Z-score, and SPIKE/DROP/NORMAL flags

### How to Run Locally
1. python src/olap_duckdb.py
2. cd finops_dbt
3. dbt run --profiles-dir .
4. dbt test --profiles-dir .

### Latest Verification
- dbt run: PASS=4 WARN=0 ERROR=0
- dbt test: PASS=18 WARN=0 ERROR=0
- Cost total check: 81537.15 across 240 rows

## Week 3: Unit Economics Allocation & Dashboard Scaffolding

### 1. dbt Unit Economics Model
- Model: finops_dbt/models/marts/mart_unit_economics_allocation.sql
- Sources: main.fact_cloud_costs and data/processed/daily_active_users.parquet
- Metrics: database_cost, compute_cost, db_cost_per_dau, compute_cost_per_dau, total_shared_cost_per_dau
- Tests: 5 not_null checks passing in finops_dbt/models/marts/schema.yml

### 2. Dashboard Data Export & Local Preview
- Export JSON: python src/export_dashboard_data.py
- Serve dashboard: cd dashboard && python -m http.server 8000
- Open http://localhost:8000 in your browser.
