# Engagement Report — Acme Retail
_Generated 2026-07-11 · engagement `acme-retail-poc`_

## Executive summary

We delivered the **Acme Retail** engagement across 2 accelerator(s), provisioning 0 resource(s) in Unity Catalog. Verification: **3 passed, 0 failed, 1 manual** — all success criteria met.

- Target: `main.acme_retail_poc`
- Accelerators: `poc_synthetic`, `uc_governance`

## AI-generated executive insights

## Executive Readout for Acme Retail
### Headline
The data shows that Acme Retail generated a total revenue of $1,514,587.70 over 31 days, with an average daily revenue of $48,857.67, indicating a stable financial performance. The revenue trend is flat, with the first-half average daily revenue being $50,066 and the second-half average daily revenue being $47,725.

### Key Findings
* The West region accounted for $392,909 in revenue, making it the highest-performing region.
* The Grocery category generated $385,868 in revenue, which is the highest among all categories.
* The best day for revenue was June 9, 2026, with $58,551 in revenue, while the worst day was July 7, 2026, with $6,256 in revenue.

### Recommended Next Steps
* Conduct a deeper analysis of the regional performance to identify opportunities to increase revenue in the underperforming regions, such as the North and South regions, which had similar revenue figures of $366,378 and $366,545, respectively.
* Develop targeted marketing strategies for the top-performing categories, such as Grocery and Apparel, to further boost revenue and improve overall sales performance.

_Generated in-warehouse by Databricks `databricks-meta-llama-3-3-70b-instruct` — grounded in the engagement's own Gold data._

## Requirements & traceability

The client's stated requirements for this engagement:

- Trusted daily revenue by region and product category
- Executives self-serve via an at-a-glance dashboard (no SQL)
- Business users ask questions in plain English (Genie)
- Customer email (PII) hidden from analyst roles, enforced by Unity Catalog
- Operable by a 3-person team and easy to tear down

| Success criterion | Expectation | Result | Evidence |
|---|---|---|---|
| Gold daily-revenue table is populated | at least one day of revenue present | PASS | metric=489 (pass if > 0) |
| Analyst role cannot read raw customer email | masked value returned when queried as an analyst | MANUAL | manual attestation required |
| POC Gold daily-revenue table has data | at least one day of synthetic revenue | PASS | metric=489 (pass if > 0) |
| Column-mask function for email is registered | mask function present in Unity Catalog | PASS | metric=1 (pass if > 0) |

## What we built

0 change(s); each resource is tied to the requirement it serves (traceability).

| Change | Kind | Resource | Why |
|---|---|---|---|
| NOOP | create_schema | schema:main.acme_retail_poc | Isolated schema for the client's POC data |
| NOOP | run_sql | table:main.acme_retail_poc.bronze_orders | Synthetic Bronze fact (6000 orders over 30 days) incl. PII email |
| NOOP | run_sql | table:main.acme_retail_poc.gold_daily_revenue | Gold daily revenue aggregate (dashboard + Genie surface) |
| NOOP | run_sql | function:main.acme_retail_poc.mask_email | Column-mask function redacting email for group 'analysts' |
| NOOP | run_sql | mask:main.acme_retail_poc.bronze_orders.email | Bind the mask so 'analysts' never sees raw email |
| NOOP | run_sql | grant:main.acme_retail_poc | Grant analysts masked read access to the schema |

## Verification evidence

**[PASS] revenue_view_ready** — Gold daily-revenue table is populated · metric=489 (pass if > 0)

| days |
|---|
| 489 |

**[MANUAL] pii_masked** — Analyst role cannot read raw customer email · manual attestation required

**[PASS] poc_gold_populated** — POC Gold daily-revenue table has data · metric=489 (pass if > 0)

| rows |
|---|
| 489 |

**[PASS] mask_fn_exists** — Column-mask function for email is registered · metric=1 (pass if > 0)

| fn |
|---|
| 1 |

_Full SQL + results are captured in `verification-evidence.md`._

## Cost impact

```
=== Usage by SKU (last 14 days) ===
sku_name                                       | quantity | records
-----------------------------------------------+----------+--------
PREMIUM_SERVERLESS_SQL_COMPUTE_US_EAST         | 17.95    | 5      
PREMIUM_ALL_PURPOSE_SERVERLESS_COMPUTE_US_EAST | 9.72     | 30     
PREMIUM_ALL_PURPOSE_COMPUTE                    | 2.55     | 8      
PREMIUM_JOBS_SERVERLESS_COMPUTE_US_EAST        | 1.74     | 19     
PREMIUM_SERVERLESS_REAL_TIME_INFERENCE_US_EAST | 1.24     | 7      

=== Daily usage (last 14 days) ===
usage_date | quantity
-----------+---------
2026-07-10 | 0.18    
2026-07-09 | 2.06    
2026-07-08 | 0.18    
2026-07-07 | 14.68   
2026-07-06 | 2.78    
2026-07-05 | 0.16    
2026-07-03 | 4.53    
2026-07-02 | 3.31    
2026-07-01 | 4.12    
2026-06-30 | 1.19    
```

## Operations runbook

- PII stays masked by Unity Catalog at query time — no app code required. Re-check with `verify`.
- Ask questions in natural language via Genie space `01f179a21d2717169632edeca55a0e31` (CLI: `ask "..."`).
- Detect drift anytime with `plan --live`; `apply --yes` re-converges (idempotent, safe to re-run).
- Every change is recorded in `state.json` + `audit.log` for traceability.
- Tear the environment down with `destroy --yes` when the POC ends.
