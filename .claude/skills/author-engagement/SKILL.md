---
name: author-engagement
description: Turn a client use-case brief or requirements into a runnable engagement.yaml — choose which capabilities/blueprints to use, the target schema, config, and success criteria. Use for "create a POC/engagement from this brief", "turn these requirements into a build", "start a new client engagement".
---

# Author an engagement from a brief

This is the judgment that starts every engagement: read a messy brief and decide
*what to build*. Mechanics (folder + starter file) are handled by the CLI; your job
is the mapping.

## Steps
1. **Scaffold** (deterministic): `python -m ps_platform init <slug> --blueprints <list>`
   creates `engagements/<slug>/engagement.yaml` + `use-case.md`. If no `--blueprints`,
   it defaults to `poc_synthetic,uc_governance`.
2. **Save the brief** into `engagements/<slug>/use-case.md`.
3. **Map brief -> config** by editing `engagement.yaml`. Trace each choice to a line
   in the brief (see `engagements/acme-retail-poc/` as the worked example).
4. **Build**: `python -m ps_platform poc engagements/<slug>` (or step through with the
   individual capability skills).

## Blueprint chooser (need -> capability)
| The client wants… | Use blueprint | Skill |
|---|---|---|
| Realistic demo data, no real source yet | `poc_synthetic` | medallion-pipeline |
| A real Bronze/Silver/Gold pipeline | `lakehouse_medallion` | medallion-pipeline |
| PII hidden from a role | `uc_governance` (`create_table: false` if masking a synthetic table) | uc-governance |
| Performance tuning lab | `perf_lab` | — |
| Failure/recovery drills | `chaos_drills` | — |

Then layer on: a Genie space + AI insights (`genie-insights` skill) and dashboards
(`dashboards` skill) — `poc` does all of it in one shot.

## Config to fill
`config.poc` (rows/days/regions/categories/email_domain), `config.governance`
(table/column/group/create_table), `config.genie.tables`, `config.dashboard`
(date_col/measure_col/category_col), `requirements` (one per brief need),
`success_criteria` (measurable, with `check_sql`).

A starter template is bundled at `templates/engagement.yaml`. See `CLAUDE.md`.
