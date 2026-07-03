# Statement of Work — Northwind Retail Lakehouse (Simulated)

## Phase 1 — Foundation (this repo)

| # | Deliverable | Acceptance |
|---|-------------|-----------|
| 1 | Medallion lakehouse (Bronze/Silver/Gold) deployed via Asset Bundles | One-command deploy to a clean workspace |
| 2 | DLT pipeline with declarative quality gates at Silver | Malformed records quarantined, not propagated; expectations report visible |
| 3 | Unity Catalog governance: catalog layout, grants, PII column masks, service principal ownership | Analyst role provably cannot read raw PII (audit query included) |
| 4 | FinOps pack: health-check scanner + cost anomaly alert | Sample report generated against the live workspace |
| 5 | Day-2 runbooks for the 4 highest-likelihood failure modes | Each runbook validated by deliberately triggering the failure (chaos drills) |
| 6 | Governed natural-language access to Gold (Genie/MCP) | One business question answered end-to-end in the demo |

## Assumptions
- Databricks workspace provisioned with Unity Catalog enabled.
- Synthetic data stands in for POS/ERP feeds; connector work is Phase 2.
- Free/trial tier limitations documented in ADRs where they forced substitutions.

## Explicitly out of scope
- ML model development, legacy warehouse migration, real-time (<1 min) SLAs,
  SSO/SCIM setup, disaster-recovery across regions.

## Engagement principles
- Every architecture decision recorded as an ADR before code is written.
- Handover-first: if the client team can't run it, it isn't done.
