with costs as (
    select
        cast(ChargePeriodStart as date) as charge_date,
        sum(case when lower(ServiceCategory) like '%database%' or lower(ServiceCategory) like '%storage%' then EffectiveCost else 0.0 end) as database_cost,
        sum(case when lower(ServiceCategory) like '%compute%' then EffectiveCost else 0.0 end) as compute_cost,
        sum(EffectiveCost) as total_effective_cost
    from {{ ref('stg_focus_costs') }}
    group by 1
),

dau as (
    select
        cast(activity_date as date) as charge_date,
        sum(daily_active_users) as daily_active_users
    from read_parquet('../data/raw/daily_active_users.parquet')
    group by 1
)

select
    c.charge_date,
    d.daily_active_users,
    round(c.database_cost, 4) as database_cost,
    round(c.compute_cost, 4) as compute_cost,
    round(c.total_effective_cost, 4) as total_effective_cost,
    round(c.database_cost / nullif(d.daily_active_users, 0), 6) as db_cost_per_dau,
    round(c.compute_cost / nullif(d.daily_active_users, 0), 6) as compute_cost_per_dau,
    round((c.database_cost + c.compute_cost) / nullif(d.daily_active_users, 0), 6) as total_shared_cost_per_dau
from costs c
inner join dau d
    on c.charge_date = d.charge_date
order by c.charge_date
