# FinOpsFlow project structure

- data/raw/ — mock AWS CUR and Azure billing files as received
- data/parquet/ — ingested billing data converted to Parquet
- src/ingestion/ — Python scripts that read raw billing files
- src/focus/ — mapping logic into the FOCUS 1.0 schema
- dbt/ — SQL models for aggregation and unit economics
- dashboard/ — Superset / React dashboard configuration and notes

notes
notes