# Engagement Report — Northwind Retail
_Generated 2026-07-07 · engagement `northwind-retail`_

## Requirements
- POS event stream lands in BI-ready Gold within 15 minutes
- PII (customer email) is hidden from analyst roles
- Pipeline is operable by a 3-person data team after handover

## Provisioning plan
11 change(s) to apply.

| Change | Kind | Resource | Why |
|--------|------|----------|-----|
| CREATE | create_schema | `schema:main.northwind` | Isolated target schema for the client's medallion tables |
| CREATE | deploy_notebook | `notebook:/Shared/ps_platform/northwind-retail/dlt_medallion` | Bronze/Silver/Gold transforms with DLT quality expectations |
| CREATE | create_pipeline | `pipeline:ps_northwind-retail_medallion` | Serverless DLT pipeline that runs the medallion end-to-end |
| CREATE | run_sql | `table:main.northwind.customers` | Governed dimension carrying PII (email) |
| CREATE | run_sql | `function:main.northwind.mask_email` | Column-mask function redacting email for group 'analysts' |
| CREATE | run_sql | `mask:main.northwind.customers.email` | Bind the mask so 'analysts' never sees raw email |
| CREATE | run_sql | `grant:main.northwind` | Grant analysts masked read access to the schema |
| CREATE | deploy_notebook | `notebook:/Shared/ps_platform/northwind-retail/perf/01_diagnosis` | Reproducible shuffle/skew pathology with Spark-UI evidence |
| CREATE | deploy_notebook | `notebook:/Shared/ps_platform/northwind-retail/perf/02_fixes` | AQE, skew hints and salting fixes with before/after metrics |
| CREATE | deploy_notebook | `notebook:/Shared/ps_platform/northwind-retail/chaos/schema_drift` | Practise detecting/recovering from upstream schema drift |
| CREATE | deploy_notebook | `notebook:/Shared/ps_platform/northwind-retail/chaos/malformed_flood` | Practise quarantining a flood of malformed records |
