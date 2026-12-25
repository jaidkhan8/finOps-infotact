# FinOpsFlow data quality checks

## Purpose
Before FinOpsFlow data is used for dashboards or anomaly detection, the normalized billing data should pass basic quality checks. These checks help catch mapping errors early, especially when AWS and Azure use different field names for the same concept.

## Checks to run after normalization

1. Required fields are present
   - ChargePeriodStart
   - BilledCost
   - ServiceName
   - ServiceCategory
   - BillingCurrency
   - ProviderName

2. No unknown service mapping
   - ServiceName should not be "Unknown".
   - ServiceCategory should not be "Other" for known Azure services.
   - Azure MeterCategory should map to ServiceName.
   - Azure BillingCurrencyCode should map to BillingCurrency.

3. Cost values are valid
   - BilledCost should be numeric.
   - Negative costs should be flagged for review unless they are credits or refunds.
   - Total BilledCost after normalization should match the source file total.

4. Date values are valid
   - ChargePeriodStart should parse as a date.
   - Records outside the billing period should be flagged.

5. Duplicate check
   - The same provider, service, date, resource, and cost should not appear twice unless the source file contains separate charge lines.

## Why this matters
If Azure fields are mapped incorrectly, dashboards can show Unknown services and anomaly detection can fail because it expects normalized column names such as ChargePeriodStart and BilledCost. Running these checks after ingestion will make Week 3 dashboard and anomaly work more reliable.