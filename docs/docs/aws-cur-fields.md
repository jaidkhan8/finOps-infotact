# AWS Cost & Usage Report fields to map

Key source fields I need to understand before ingestion:
lineItem/UsageStartDate, lineItem/UsageAccountId,
lineItem/ProductCode, lineItem/UsageType, lineItem/UnblendedCost,
and resource tags. These will later map into FOCUS columns such
as ChargePeriodStart, SubAccountId, ServiceName and EffectiveCost.