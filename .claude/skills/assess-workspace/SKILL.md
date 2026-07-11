---
name: assess-workspace
description: Run a read-only assessment of a client's Databricks workspace and interpret the findings. Use when the user wants to discover, audit, or profile an existing catalog or schema, find PII/cost/performance issues, or decide which blueprints to apply.
---

# Assess a client workspace

The opening move of an engagement — a read-only scan that never mutates anything.

## Steps

1. **Run discovery:**
   `python -m ps_platform discover --catalog <C> [--schema <S>] --ai [--profile <P>]`
   - `--ai` uses semantic `ai_classify` for PII detection (catches PII in
     innocuously-named columns that name-matching misses). Recommended.
   - `--profile` targets a non-default client workspace (see `profiles.yml`).
2. **Read** the ranked findings printed to console and the full report written
   under `assessments/`.
3. **Interpret for the user:**
   - Lead with HIGH findings (unmasked PII especially).
   - Summarize the cost signal and performance/hygiene issues.
   - Each finding already maps to a remediating blueprint — surface the
     recommended blueprint list.
4. **Offer the next step:** scaffold an engagement from the recommended blueprints
   (use the `new-poc` or `run-engagement` skill).

Discovery is read-only and safe to run against any client workspace. See
`CLAUDE.md` for detector details.
