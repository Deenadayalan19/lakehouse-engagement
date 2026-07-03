-- Unity Catalog setup — Day 25 (ADR-003 material).
-- Run once per environment; parameterize catalog name per target.

CREATE CATALOG IF NOT EXISTS northwind_dev;
CREATE SCHEMA IF NOT EXISTS northwind_dev.bronze;
CREATE SCHEMA IF NOT EXISTS northwind_dev.silver;
CREATE SCHEMA IF NOT EXISTS northwind_dev.gold;
CREATE SCHEMA IF NOT EXISTS northwind_dev.landing;   -- volumes for files/checkpoints

-- Volumes for landing + streaming state
CREATE VOLUME IF NOT EXISTS northwind_dev.landing.pos;

-- PII masking (ADR-003): analysts see the table, never the raw PII.
CREATE OR REPLACE FUNCTION northwind_dev.gold.mask_email(email STRING)
RETURNS STRING
RETURN CASE
  WHEN is_account_group_member('pii_readers') THEN email
  ELSE regexp_replace(email, '^[^@]+', '***')
END;

-- Apply after the customers table exists:
-- ALTER TABLE northwind_dev.silver.customers
--   ALTER COLUMN email SET MASK northwind_dev.gold.mask_email;

-- Grants sketch (complete on Day 25 — WHO gets WHAT is the ADR):
-- GRANT USE CATALOG ON CATALOG northwind_dev TO `analysts`;
-- GRANT SELECT ON SCHEMA northwind_dev.gold TO `analysts`;
-- Note: analysts get GOLD only. Silver/Bronze stay engineering-only. Why? -> ADR-003.

-- Audit proof for success criterion #2 (zero raw PII to analysts):
-- SELECT * FROM system.access.audit
-- WHERE request_params.table_full_name LIKE 'northwind%customers%'
-- ORDER BY event_time DESC LIMIT 50;
