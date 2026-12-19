select
    ProviderName,
    BillingAccountId,
    ServiceCategory,
    cast(ChargePeriodStart as date) as charge_date,
    cast(EffectiveCost as double) as effective_cost,
    cast(BilledCost as double) as billed_cost
from "finops_olap"."main"."focus_costs"