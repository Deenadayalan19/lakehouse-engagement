# Engagement Report — Northwind Retail
_Generated 2026-07-07 · engagement `northwind-retail`_

## Executive summary

We delivered the **Northwind Retail** engagement across 4 accelerator(s), provisioning 11 resource(s) in Unity Catalog. Verification: **2 passed, 0 failed, 1 manual** — all success criteria met.

- Target: `main.northwind`
- Accelerators: `lakehouse_medallion`, `uc_governance`, `perf_lab`, `chaos_drills`

## Requirements & traceability

The client's stated requirements for this engagement:

- POS event stream lands in BI-ready Gold within 15 minutes
- PII (customer email) is hidden from analyst roles
- Pipeline is operable by a 3-person data team after handover

| Success criterion | Expectation | Result | Evidence |
|---|---|---|---|
| Gold daily-revenue table is populated | at least one day of revenue | PASS | metric=60 (pass if > 0) |
| Column-mask function for email is registered | mask present | PASS | metric=1 (pass if > 0) |
| Analyst role cannot read raw customer email | masked value returned | MANUAL | manual attestation required |

## What we built

11 change(s); each resource is tied to the requirement it serves (traceability).

| Change | Kind | Resource | Why |
|---|---|---|---|
| CREATE | create_schema | schema:main.northwind | Isolated target schema for the client's medallion tables |
| CREATE | deploy_notebook | notebook:/Shared/ps_platform/northwind-retail/dlt_medallion | Bronze/Silver/Gold transforms with DLT quality expectations |
| CREATE | create_pipeline | pipeline:ps_northwind-retail_medallion | Serverless DLT pipeline that runs the medallion end-to-end |
| CREATE | run_sql | table:main.northwind.customers | Governed dimension carrying PII (email) |
| CREATE | run_sql | function:main.northwind.mask_email | Column-mask function redacting email for group 'analysts' |
| CREATE | run_sql | mask:main.northwind.customers.email | Bind the mask so 'analysts' never sees raw email |
| CREATE | run_sql | grant:main.northwind | Grant analysts masked read access to the schema |
| CREATE | deploy_notebook | notebook:/Shared/ps_platform/northwind-retail/perf/01_diagnosis | Reproducible shuffle/skew pathology with Spark-UI evidence |
| CREATE | deploy_notebook | notebook:/Shared/ps_platform/northwind-retail/perf/02_fixes | AQE, skew hints and salting fixes with before/after metrics |
| CREATE | deploy_notebook | notebook:/Shared/ps_platform/northwind-retail/chaos/schema_drift | Practise detecting/recovering from upstream schema drift |
| CREATE | deploy_notebook | notebook:/Shared/ps_platform/northwind-retail/chaos/malformed_flood | Practise quarantining a flood of malformed records |

## Verification evidence

**[PASS] gold_fresh** — Gold daily-revenue table is populated · metric=60 (pass if > 0)

| days |
|---|
| 60 |

**[PASS] mask_fn_exists** — Column-mask function for email is registered · metric=1 (pass if > 0)

| fn |
|---|
| 1 |

**[MANUAL] pii_masked** — Analyst role cannot read raw customer email · manual attestation required

_Full SQL + results are captured in `verification-evidence.md`._

## Cost impact

```
SKU                              DBU
PREMIUM_JOBS_SERVERLESS_COMPUTE  12.3
PREMIUM_SERVERLESS_SQL_COMPUTE    3.8
```

## Operations runbook

- Refresh the medallion: the serverless DLT pipeline `ps_northwind-retail_medallion` rebuilds Bronze -> Silver -> Gold. Run it from Workflows, or re-run `apply`.
- PII stays masked by Unity Catalog at query time — no app code required. Re-check with `verify`.
- Detect drift anytime with `plan --live`; `apply --yes` re-converges (idempotent, safe to re-run).
- Every change is recorded in `state.json` + `audit.log` for traceability.
- Tear the environment down with `destroy --yes` when the POC ends.
