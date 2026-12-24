# Azure billing fields to map into FOCUS

Azure Cost Management exports need to be normalised into the same
FOCUS-style schema used for AWS billing data. The first fields to
validate against a sample Azure export are:

| Azure source field | Planned FOCUS field | Purpose |
|---|---|---|
| Date | ChargePeriodStart | Start of the usage or charge period |
| BillingAccountId | BillingAccountId | Top-level billing account |
| SubscriptionId | SubAccountId | Subscription that incurred the cost |
| SubscriptionName | SubAccountName | Readable subscription name |
| ResourceGroup | ResourceGroupName | Resource group for grouping costs |
| ResourceId | ResourceId | Azure resource that generated the charge |
| MeterCategory | ServiceName | Azure service category |
| MeterSubCategory | ServiceSubcategory | More specific service grouping |
| MeterName | SkuId | Meter or SKU used for pricing |
| Quantity | ConsumedQuantity | Amount of usage consumed |
| UnitOfMeasure | ConsumedUnit | Unit used to measure consumption |
| EffectivePrice | ListUnitPrice | Unit price before final cost calculation |
| CostInBillingCurrency | EffectiveCost | Final cost in the billing currency |
| BillingCurrency | BillingCurrency | Currency used for the charge |
| ChargeType | ChargeCategory | Usage, purchase, refund, or adjustment |
| Tags | Tags | Resource tags for team and project allocation |

## Validation checks before ingestion

- Confirm the exact column names in a real Azure export.
- Check whether Date contains a date only or a full timestamp.
- Verify that CostInBillingCurrency matches quantity and price.
- Keep ResourceId unchanged so costs can be traced to resources.
- Parse Tags consistently before using them for cost allocation.