---
name: discovery
description: Assess or audit an existing Databricks workspace read-only — inventory tables, find unmasked PII, cost waste, small-file/performance and hygiene issues, and decide which blueprints to apply. Use for "assess/audit/profile the workspace", "what should we fix", "find PII/cost problems".
---

# Discovery — read-only workspace assessment

The opening move of an engagement. Never mutates anything.

## Run it
`python -m ps_platform discover --catalog <C> [--schema <S>] [--ai] [--profile <P>]`
- `--ai` upgrades PII detection from column-name matching to **semantic
  classification** (`ai_classify` reads column *contents*) — catches PII in
  innocuously-named columns (`notes`, `ref`) that name matching misses. Prefer it.
- `--profile` targets a non-default client workspace (see `profiles.yml`).
- Writes a ranked report to `assessments/<scope>-assessment.md`.

## What it detects (see `ps_platform/discovery/detectors.py`)
Unmasked PII (HIGH), classic all-purpose compute spend, small-file problems,
unpartitioned large tables, stale + undocumented tables. Each finding maps to a
remediating blueprint.

## How to interpret for the client
1. Lead with HIGH findings — unmasked PII especially.
2. Summarize the cost signal and top performance/hygiene issues.
3. Surface the **recommended blueprints** (the report already maps findings →
   blueprints) and offer to scaffold an engagement (see the `author-engagement` skill).

## Gotchas
- Inventory uses `DESCRIBE DETAIL` per table (capped at 250) — can be slow on huge
  estates; it degrades gracefully.
- `--ai` needs a batch-capable model for `ai_classify` (llama / gpt-oss — NOT the
  Claude endpoints). Mask cross-check reads `information_schema.column_masks`.
- Pipeline-internal objects (`__materialization_*`, `event_log_*`) are auto-excluded.

See `CLAUDE.md` for the command surface.
