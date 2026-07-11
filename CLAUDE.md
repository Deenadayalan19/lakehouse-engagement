# CLAUDE.md — Databricks Professional-Services Platform

This file is auto-loaded by Claude Code. It is the single source of truth for
what this platform does and how to drive it. **The interface is Claude**: a
consultant talks to Claude, Claude runs the `ps_platform` CLI, and the CLI
provisions/introspects Databricks deterministically via the SDK.

## What this is

A reusable platform for a Databricks Professional-Services **team** — not a
single-client portfolio. It runs one client engagement end-to-end: discover an
existing workspace, design an engagement from a brief, build the resources
(schemas, medallion pipelines, governance, dashboards, Genie), verify against
success criteria, and hand over client-ready deliverables. Each engagement is an
isolated folder under `engagements/<slug>/`.

Design stance: an IaC-style engine (Plan → Apply → Verify → Report), dry-run by
default, idempotent, with a state file + audit log. Every resource carries a
`reason` tying it to a client requirement (traceability). It is **not** a generic
connection wrapper — it encodes PS expertise as opinionated *blueprints*.

## Setup

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # Windows; use bin/ on *nix
# .env (gitignored) holds credentials for the DEFAULT workspace:
#   DATABRICKS_HOST=https://<host>.azuredatabricks.net
#   DATABRICKS_TOKEN=dapi...
#   GENIE_SPACE_ID=            (optional, for `ask`)
```

Run everything as `PY=.venv/Scripts/python; $PY -m ps_platform <command>`.
On Windows console, prefix with `PYTHONUTF8=1` and keep output ASCII (cp1252
can't encode `└`, `—`, etc.).

## Commands (the whole surface)

| Command | What it does |
|---|---|
| `discover --catalog C [--schema S] [--ai]` | Read-only workspace assessment → ranked findings + report. `--ai` = semantic PII via `ai_classify`. |
| `plan <eng> [--live]` | Diff desired vs state (`--live` also diffs the real workspace → drift). |
| `apply <eng> [--yes]` | Dry-run by default; `--yes` provisions. Recovery-aware, idempotent. |
| `destroy <eng> [--yes]` | Tear down recorded resources (reverse order, schema CASCADE). |
| `verify <eng> [--strict]` | Run success-criteria SQL, evaluate results, capture evidence. `--strict` exits non-zero on failure. |
| `report <eng>` | Client deliverable: `report.md` + styled `report.html` (with AI insights). |
| `insights <eng>` | AI executive narrative (`ai_query`) + `ai_forecast` outlook. |
| `lineage <eng>` | Render UC table lineage (`system.access.table_lineage`) → Mermaid graph. |
| `dashboard <eng>` | Create/publish a Databricks AI/BI (Lakeview) dashboard. |
| `visual <eng>` | Self-contained HTML dashboard (SVG, offline, no Databricks login). |
| `genie-space <eng>` | Create/update a Genie space over the Gold tables. |
| `ask "<question>"` | Natural-language Q&A via Genie (needs `GENIE_SPACE_ID`). |
| `poc <eng>` | One-shot: apply → Genie → dashboards → insights → verify → deliverable. |
| `health <eng>` | FinOps cost summary from `system.billing.usage`. |
| `doctor [<eng>] [--profile P]` | Verify connectivity + show authenticated identity. |
| `profiles` | List configured client-workspace profiles. |
| `blueprints` | List available blueprints. |

Typical flow: `doctor` → `discover --ai` → author `engagement.yaml` → `plan --live`
→ `apply --yes` → `genie-space` → `dashboard`/`visual` → `insights` → `verify --strict`
→ `report`. Or just `poc <eng>` to do it all.

## Architecture

```
ps_platform/
  drivers/        thin Databricks SDK adapters
    connection.py   profile-aware WorkspaceClient (contextvar active profile)
    profiles.py     named client workspaces (pat / oauth-m2m / databricks-cfg)
    sql.py          Statement Execution API (run_sql -> SqlResult)
    workspace.py    upload/delete notebooks
    jobs.py         submit notebook runs
    pipelines.py    create/run/delete DLT pipelines
    uc.py           read-only Unity Catalog introspection
    genie.py        Genie Q&A (ask) + ensure_space (create/update)
    dashboards.py   Lakeview AI/BI dashboards (create/publish/trash)
    monitoring.py   Lakehouse Monitoring (quality_monitors create/get/delete)
  engagement/     the engine
    model.py        Engagement + Resource + SuccessCriterion (from engagement.yaml)
    plan.py         build_plan (offline or --live drift) -> Plan/Action
    drift.py        live existence probes per resource kind
    executor.py     apply (recovery-aware) + destroy (teardown/rollback)
    state.py        state.json (idempotency) + audit.log
    verify.py       run criteria, evaluate results, capture evidence
    report.py       structured deliverable -> markdown + styled HTML
    visual_dashboard.py  self-contained SVG HTML dashboard
  blueprints/     opinionated PS accelerators (register into a registry)
    lakehouse_medallion, uc_governance, perf_lab, chaos_drills, poc_synthetic,
    lakehouse_monitoring
  discovery/      read-only assessment: inventory + detectors + report
  insights/       AI Insight Engine: gather (profile) + forecast + narrate
  lineage.py      UC table lineage from system.access.table_lineage -> Mermaid
  finops.py       cost summary
  cli.py          argparse entrypoint (python -m ps_platform)
engagements/<slug>/  engagement.yaml, state.json, audit.log, deliverables/
```

## Key concepts

- **Blueprint**: emits desired `Resource`s + promises `SuccessCriterion`s. Add one
  by subclassing `Blueprint`, `register()`-ing it, and importing it in
  `blueprints/__init__.py`. Resource `id`s are prefixed (`schema:`, `notebook:`,
  `pipeline:`, `table:`, `function:`, `mask:`, `grant:`) — the prefix drives drift
  probes and teardown.
- **Multi-client profiles**: `profiles.yml` (gitignored) names client workspaces;
  secrets are referenced by env-var name, never stored. An engagement selects one
  via `connection: {profile: <name>}`; `_load()` activates it for every driver
  call. `default` = the `.env` workspace.
- **Drift**: `plan --live` probes the real workspace; a resource recorded in state
  but missing is flagged DRIFT and recreated on `apply`. Re-running `apply` is
  always safe (idempotent).
- **POC-in-a-box**: Claude reads a client brief (`use-case.md`) and authors
  `engagement.yaml`; `poc` builds synthetic client-flavored data, governs it,
  stands up dashboards + Genie, and produces the deliverable. Example:
  `engagements/acme-retail-poc/`.

## Databricks-native AI used

- `ai_query('databricks-meta-llama-3-3-70b-instruct', prompt)` → executive
  narrative (insights). **Claude endpoints (`databricks-claude-*`) are chat-only —
  NOT batch-capable for ai_query/ai_classify; use llama / gpt-oss models.**
- `ai_forecast(TABLE(obs), horizon => '<end-date>', time_col => 'ds', value_col => 'y')`
  → `ds, y_forecast, y_upper, y_lower`. Powers the forecast outlook + dashboard overlay.
- `ai_classify(values, array(categories))` → semantic PII in `discover --ai`.

## Hard-won gotchas (do not relearn these)

- **Genie space** (`w.genie.create_space`): `serialized_space` =
  `{"version":2,"data_sources":{"tables":[{"identifier":"cat.sch.tbl"}]}}`. Tables
  must EXIST at create time. No `delete_space` — use `trash_space`.
- **Lakeview widget JSON** (`serialized_dashboard`): `create`/`publish` succeed even
  when widgets are malformed — they then render EMPTY. The query must be named
  `"main_query"`; each field `name` must mirror its expression (`SUM(\`revenue\`)`
  → name `"sum(revenue)"`) and the encoding `fieldName` must match that name.
  counter = spec version 2 (`encodings.value`); line/bar = version 3
  (`encodings.x/.y` with `scale.type`). Publish with `embed_credentials=True` +
  `warehouse_id` or the published view is blank.
- **Gold depends on Bronze**: the planner has no cross-resource dependency graph.
  Changing a Bronze-generating blueprint does NOT auto-rebuild the Gold table that
  reads from it (its own SQL is unchanged → NOOP). Re-run the Gold step manually,
  or bump its statement, when upstream data changes.
- **`uc_governance` `create_table: false`** masks an EXISTING table (composes with
  `poc_synthetic`) instead of replacing it with a sample table.
- **Synthetic data**: `rand()` seed must be foldable — use seedless `rand()` for
  spread and `hash(id, salt)` for stable per-row picks. Use whole-day dates
  (`date_add(current_date(), -CAST(rand()*days AS INT))`) to avoid a partial-day
  low outlier at the series edge.

## Skills (.claude/skills/) — the thinking layer

Design in three layers: **capabilities live as blueprints (code)**, **mechanics
live as CLI commands (tested)**, and **skills are thin, on-demand guidance** that
carry judgment + the hard-won gotchas — they reference this file, never duplicate it.

- **Capability skills** (one per domain, each holds its expertise + gotchas):
  `discovery`, `medallion-pipeline`, `uc-governance`, `dashboards`, `genie-insights`.
- **`author-engagement`** — read a client brief → choose blueprints/config → write
  `engagement.yaml` (bundles a template; scaffold mechanics via `init`).
- **`extend-platform`** — how to add a new blueprint/capability; bundles a blueprint
  template + `references/databricks-cookbook.md` (the verified Genie / Lakeview /
  ai_* formats). This is how the platform grows.

Rule for adding a skill: only if it carries real judgment or reference depth the
CLI/CLAUDE.md don't. Put mechanics in a CLI command, not skill prose.

## Conventions

- Never commit secrets: `.env`, `profiles.yml`, `*.token` are gitignored.
- Don't push to GitHub during testing — commit locally; push only for real work.
- Match surrounding code style; keep console output ASCII on Windows.
