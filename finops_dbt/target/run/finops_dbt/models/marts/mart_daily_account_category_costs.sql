
    

    create  table
      "finops_olap"."main"."mart_daily_account_category_costs__dbt_tmp"
  
    
    as (
      ﻿select
    charge_date,
    ProviderName,
    BillingAccountId,
    ServiceCategory,
    round(sum(effective_cost), 2) as total_effective_cost,
    round(sum(billed_cost), 2) as total_billed_cost
from "finops_olap"."main"."stg_focus_costs"
group by 1, 2, 3, 4
order by charge_date, ProviderName, BillingAccountId, ServiceCategory
    );
    
  