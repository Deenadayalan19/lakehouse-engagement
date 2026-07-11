---
name: uc-governance
description: Enforce Unity Catalog governance on Databricks — PII column masking, schema grants, and row-level security — provably at query time. Use for "mask PII", "hide email from analysts", "set up governance", "column mask", "row-level security", "grants".
---

# Unity Catalog governance

Capability = the `uc_governance` blueprint
(`ps_platform/blueprints/uc_governance.py`). Governance is enforced by Unity
Catalog *at query time*, not by application code.

## What it builds
A column-mask function (`is_account_group_member('<group>')` -> `***REDACTED***`
for that group, raw value otherwise), the `SET MASK` binding, and a schema-level
read grant. Success criterion checks the mask function exists.

## Key config (`config.governance`)
- `table`, `column`, `group` (default `customers` / `email` / `analysts`).
- **`create_table: false`** — mask an EXISTING table instead of creating a sample
  one. This is how governance composes with `poc_synthetic` (mask the synthetic
  `bronze_orders.email` rather than replacing it). Always set this when the table
  is produced by another blueprint.

## Verify
`information_schema.column_masks` lists bound masks. Whether an *analyst* actually
sees the redacted value is a **manual attestation** (needs an analyst session) —
`verify` correctly marks it MANUAL, not PASS.

## Gotchas
- A mask binding is lost if the table is later `CREATE OR REPLACE`d — that shows up
  as DRIFT on `plan --live`; re-`apply` to re-bind.
- Extending to **row-level security**: add a row-filter function + `SET ROW FILTER`
  as another `run_sql` resource (see `extend-platform`).

See `CLAUDE.md`.
