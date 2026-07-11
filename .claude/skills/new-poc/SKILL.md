---
name: new-poc
description: Scaffold and build a full Databricks proof-of-concept from a client use-case brief. Use when the user wants to create a new POC, turn a client brief or requirements doc into a working demo, or spin up an engagement from scratch.
---

# New POC from a client brief

Turn a client's use-case brief into a complete, governed, visual proof-of-concept.
The mapping (brief → engagement) is yours to author; the platform builds it.

## Steps

1. **Get the brief.** If the user pastes or points to a document, read it. Save it
   verbatim as `engagements/<slug>/use-case.md`.
2. **Author the engagement.** Create `engagements/<slug>/engagement.yaml`:
   - `slug`, `catalog` (usually `main`), `schema` = `<slug_with_underscores>`.
   - **Blueprints**: `poc_synthetic` for synthetic client-flavored data; add
     `uc_governance` when there's PII (set `config.governance.create_table: false`
     so it masks the synthetic table instead of replacing it); use
     `lakehouse_medallion` instead if the client has a real streaming source.
   - `config.poc` (rows, days, regions, categories, email_domain),
     `config.governance` (table, column, group, create_table:false),
     `config.genie.tables`, `config.dashboard` (date_col/measure_col/category_col).
   - `requirements`: one line per client need. `success_criteria`: measurable, with
     `check_sql` where possible.
   - Trace each choice back to a line in the brief (see
     `engagements/acme-retail-poc/` as the worked example).
3. **Check connectivity:** `python -m ps_platform doctor engagements/<slug>`.
4. **Build it in one shot:** `python -m ps_platform poc engagements/<slug>`.
5. **Report back:** share the published dashboard URL, the Genie space id, the AI
   insight highlights, and the verify pass/fail. Point to the deliverables
   (`report.html`, `dashboard.html`).

Read `CLAUDE.md` for command details, blueprint options, and the gotchas
(Lakeview widget format, batch-capable AI models, Gold-depends-on-Bronze). Never
invent numbers — insights and the forecast are computed from the built data.
