# FinOpsFlow unit economics metrics

## Purpose
FinOpsFlow should not only show total cloud spend. It should show what that spend means per unit of business activity, so cost growth can be judged against user and revenue growth instead of in isolation.

## Core metrics

1. Cost per premium user
   - Formula: total EffectiveCost for the period / premium users in the period
   - Uses normalized FOCUS fields: ChargePeriodStart, EffectiveCost, ProviderName, ServiceName
   - Question it answers: is serving each paying user getting cheaper or more expensive over time?

2. Cost per active user
   - Formula: total EffectiveCost for the period / active users in the period
   - Question it answers: how much infrastructure cost sits behind every user who actually used the product?

3. Cost by service category
   - Formula: sum of EffectiveCost grouped by ServiceCategory and ProviderName
   - Question it answers: which services (compute, storage, database, networking) drive the bill on AWS vs Azure?

4. Cost anomaly flag
   - Rule: flag a day where total EffectiveCost is more than 20% above the previous 7-day average for the same provider
   - Question it answers: did spend spike suddenly, and on which ServiceName and ResourceId?

## Data needed before these can run
- Normalized billing rows passing the data quality checks
- A daily premium-user and active-user count to join on ChargePeriodStart
- Consistent BillingCurrency, or a conversion step before aggregation

## Why this matters
Dashboards built on total cost alone cannot separate healthy growth from waste. These metrics give the Week 3 dashboard and anomaly work a fixed definition to build against, instead of each chart inventing its own formula.
