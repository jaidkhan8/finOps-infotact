with fact_costs as (
    select
        cast(ChargePeriodStart as date) as charge_date,
        sum(
            case
                when lower(coalesce(ServiceCategory, '')) like '%database%'
                  or lower(coalesce(ServiceCategory, '')) like '%storage%'
                  or lower(coalesce(ServiceName, '')) like '%database%'
                  or lower(coalesce(ServiceName, '')) like '%rds%'
                  or lower(coalesce(ServiceName, '')) like '%sql%'
                then coalesce(EffectiveCost, BilledCost, 0.0)
                else 0.0
            end
        ) as database_cost,
        sum(
            case
                when lower(coalesce(ServiceCategory, '')) like '%compute%'
                  or lower(coalesce(ServiceName, '')) like '%compute%'
                  or lower(coalesce(ServiceName, '')) like '%ec2%'
                  or lower(coalesce(ServiceName, '')) like '%vm%'
                then coalesce(EffectiveCost, BilledCost, 0.0)
                else 0.0
            end
        ) as compute_cost,
        sum(coalesce(EffectiveCost, BilledCost, 0.0)) as total_effective_cost
    from {{ source('finops_olap', 'fact_cloud_costs') }}
    group by 1
),

dau as (
    select
        cast(usage_date as date) as charge_date,
        sum(coalesce(daily_active_users, 0)) as daily_active_users,
        sum(coalesce(premium_active_users, 0)) as premium_active_users,
        sum(coalesce(api_calls, 0)) as api_calls
    from read_parquet('../data/processed/daily_active_users.parquet')
    group by 1
)

select
    c.charge_date,
    d.daily_active_users,
    d.premium_active_users,
    d.api_calls,
    round(c.database_cost, 4) as database_cost,
    round(c.compute_cost, 4) as compute_cost,
    round(c.total_effective_cost, 4) as total_effective_cost,
    round(c.database_cost / nullif(d.daily_active_users, 0), 6) as db_cost_per_dau,
    round(c.compute_cost / nullif(d.daily_active_users, 0), 6) as compute_cost_per_dau,
    round((c.database_cost + c.compute_cost) / nullif(d.daily_active_users, 0), 6) as total_shared_cost_per_dau
from fact_costs c
inner join dau d
    on c.charge_date = d.charge_date
order by c.charge_date
