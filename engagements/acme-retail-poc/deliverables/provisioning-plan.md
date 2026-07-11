# Engagement Report — Acme Retail
_Generated 2026-07-11 · engagement `acme-retail-poc`_

## Executive summary

This report describes the planned **Acme Retail** engagement: 3 accelerator(s) provisioning 1 resource(s) in `main.acme_retail_poc` on Unity Catalog.

- Target: `main.acme_retail_poc`
- Accelerators: `poc_synthetic`, `uc_governance`, `lakehouse_monitoring`

## Requirements & traceability

The client's stated requirements for this engagement:

- Trusted daily revenue by region and product category
- Executives self-serve via an at-a-glance dashboard (no SQL)
- Business users ask questions in plain English (Genie)
- Customer email (PII) hidden from analyst roles, enforced by Unity Catalog
- Operable by a 3-person team and easy to tear down

## What we built

1 change(s); each resource is tied to the requirement it serves (traceability).

| Change | Kind | Resource | Why |
|---|---|---|---|
| NOOP | create_schema | schema:main.acme_retail_poc | Isolated schema for the client's POC data |
| NOOP | run_sql | table:main.acme_retail_poc.bronze_orders | Synthetic Bronze fact (6000 orders over 30 days) incl. PII email |
| NOOP | run_sql | table:main.acme_retail_poc.gold_daily_revenue | Gold daily revenue aggregate (dashboard + Genie surface) |
| NOOP | run_sql | function:main.acme_retail_poc.mask_email | Column-mask function redacting email for group 'analysts' |
| NOOP | run_sql | mask:main.acme_retail_poc.bronze_orders.email | Bind the mask so 'analysts' never sees raw email |
| NOOP | run_sql | grant:main.acme_retail_poc | Grant analysts masked read access to the schema |
| CREATE | create_monitor | monitor:main.acme_retail_poc.gold_daily_revenue | Data-quality monitoring (profile + drift) on the Gold table |

## Operations runbook

- PII stays masked by Unity Catalog at query time — no app code required. Re-check with `verify`.
- Detect drift anytime with `plan --live`; `apply --yes` re-converges (idempotent, safe to re-run).
- Every change is recorded in `state.json` + `audit.log` for traceability.
- Tear the environment down with `destroy --yes` when the POC ends.
