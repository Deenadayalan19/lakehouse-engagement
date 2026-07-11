# Verification Evidence — Acme Retail

_Generated 2026-07-07 01:21 UTC._

**3 passed, 0 failed, 1 manual** of 4 criteria.

## [PASS] revenue_view_ready — Gold daily-revenue table is populated
- Expectation: at least one day of revenue present
- Result: metric=489 (pass if > 0)

```sql
SELECT count(*) AS days FROM main.acme_retail_poc.gold_daily_revenue
```

| days |
|---|
| 489 |

## [MANUAL] pii_masked — Analyst role cannot read raw customer email
- Expectation: masked value returned when queried as an analyst
- Result: manual attestation required

## [PASS] poc_gold_populated — POC Gold daily-revenue table has data
- Expectation: at least one day of synthetic revenue
- Result: metric=489 (pass if > 0)

```sql
SELECT count(*) AS rows FROM main.acme_retail_poc.gold_daily_revenue
```

| rows |
|---|
| 489 |

## [PASS] mask_fn_exists — Column-mask function for email is registered
- Expectation: mask function present in Unity Catalog
- Result: metric=1 (pass if > 0)

```sql
SELECT count(*) AS fn FROM main.information_schema.routines WHERE routine_schema='acme_retail_poc' AND routine_name='mask_email'
```

| fn |
|---|
| 1 |
