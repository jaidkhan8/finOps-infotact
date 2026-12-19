
  
  create view "finops_olap"."main"."stg_focus_costs__dbt_tmp" as (
    ﻿select
    ProviderName,
    BillingAccountId,
    ServiceCategory,
    cast(ChargePeriodStart as date) as charge_date,
    cast(EffectiveCost as double) as effective_cost,
    cast(BilledCost as double) as billed_cost
from "finops_olap"."main"."focus_costs"
  );
