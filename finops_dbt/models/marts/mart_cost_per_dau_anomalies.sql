WITH base AS (
    SELECT
        usage_date,
        total_effective_cost,
        daily_active_users,
        premium_active_users,
        api_calls,
        cost_per_dau,
        cost_per_1k_api_calls,
        AVG(cost_per_dau) OVER (
            ORDER BY usage_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS rolling_7d_avg_cost_per_dau,
        STDDEV_POP(cost_per_dau) OVER (
            ORDER BY usage_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS rolling_7d_std_cost_per_dau
    FROM {{ ref('mart_daily_cost_per_dau') }}
),
scored AS (
    SELECT
        usage_date,
        total_effective_cost,
        daily_active_users,
        premium_active_users,
        api_calls,
        cost_per_dau,
        cost_per_1k_api_calls,
        ROUND(rolling_7d_avg_cost_per_dau, 4) AS rolling_7d_avg_cost_per_dau,
        ROUND(rolling_7d_std_cost_per_dau, 4) AS rolling_7d_std_cost_per_dau,
        ROUND(
            (cost_per_dau - rolling_7d_avg_cost_per_dau)
            / NULLIF(rolling_7d_std_cost_per_dau, 0),
            4
        ) AS z_score
    FROM base
)
SELECT
    *,
    CASE
        WHEN ABS(COALESCE(z_score, 0)) >= 2.0 THEN TRUE
        ELSE FALSE
    END AS is_anomaly,
    CASE
        WHEN z_score >= 2.0 THEN 'SPIKE'
        WHEN z_score <= -2.0 THEN 'DROP'
        ELSE 'NORMAL'
    END AS anomaly_direction
FROM scored
ORDER BY usage_date
