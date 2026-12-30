ALTER TABLE focus_costs DROP COLUMN EffectiveCost;
ALTER TABLE focus_costs ALTER COLUMN BilledCost TYPE VARCHAR;
