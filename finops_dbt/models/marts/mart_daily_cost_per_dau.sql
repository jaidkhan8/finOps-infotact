WITH daily_costs AS (
    SELECT
        CAST(charge_date AS VARCHAR) AS usage_date,
        ROUND(SUM(total_effective_cost), 2) AS total_effective_cost
    FROM {{ ref('mart_daily_account_category_costs') }}
    GROUP BY 1
),
dau AS (
    SELECT
        CAST(usage_date AS VARCHAR) AS usage_date,
        daily_active_users,
        premium_active_users,
        api_calls
    FROM read_parquet('../data/processed/daily_active_users.parquet')
)
SELECT
    c.usage_date,
    c.total_effective_cost,
    d.daily_active_users,
    d.premium_active_users,
    d.api_calls,
    ROUND(c.total_effective_cost / NULLIF(d.daily_active_users, 0), 4) AS cost_per_dau,
    ROUND((c.total_effective_cost / NULLIF(d.api_calls, 0)) * 1000, 4) AS cost_per_1k_api_calls
FROM daily_costs c
LEFT JOIN dau d
    ON c.usage_date = d.usage_date
ORDER BY c.usage_date
