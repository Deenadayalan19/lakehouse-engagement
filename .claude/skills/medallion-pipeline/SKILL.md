---
name: medallion-pipeline
description: Design or build a Bronze -> Silver -> Gold medallion lakehouse on Databricks with a serverless DLT (Lakeflow Declarative) pipeline and data-quality expectations. Use for "build a pipeline", "medallion architecture", "ingest and transform", "Bronze/Silver/Gold".
---

# Medallion pipeline (DLT / Lakeflow Declarative)

Capability = the `lakehouse_medallion` blueprint
(`ps_platform/blueprints/lakehouse_medallion.py`).

## What it builds
Emits three resources: the target `schema`, a generated DLT `notebook`
(Bronze raw -> Silver quality-gated -> Gold aggregate), and a serverless DLT
`pipeline` that runs it end-to-end. Silver uses DLT expectations
(`@dlt.expect_or_drop`) so bad records are dropped and counted.

## Design choices
- **Bronze** = raw, ingested as-is. **Silver** = typed + quality-gated. **Gold** =
  business aggregate the dashboard / Genie / insights sit on (name it
  `gold_daily_revenue` so the dashboard/genie defaults line up).
- Serverless by default (auto-terminates — no idle cluster cost).
- For synthetic POC data instead of a real source, use the `poc_synthetic`
  blueprint (SQL-generated Bronze+Gold, no pipeline) — faster for demos.

## Gotchas
- **Gold depends on Bronze, but the planner has no dependency graph.** If you
  change the Bronze step, the Gold table does NOT auto-rebuild (its own SQL is
  unchanged -> NOOP). Re-run the Gold statement manually, or bump it.
- A real DLT pipeline run takes a few minutes; `apply` waits on it (timeout 900s).
- Synthetic data: `rand()` seeds must be foldable — seedless `rand()` for spread,
  `hash(id, salt)` for stable per-row picks; use whole-day dates to avoid a
  partial-day low outlier at the series edge.

See `CLAUDE.md` and the `extend-platform` skill to add pipeline variants.
