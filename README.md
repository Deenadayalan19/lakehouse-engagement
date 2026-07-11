# ps_platform — Databricks Professional-Services engagement engine

A reusable engine that drives a Databricks engagement end to end. A client is a
declarative `engagement.yaml`; the platform expands opinionated **blueprints**
into a **plan**, applies it idempotently, **verifies** the SOW's success
criteria, and produces a client **report** — all through one CLI.

## Layers

```
ps_platform/
  drivers/      thin Databricks SDK adapters (connection, sql, workspace, jobs, pipelines, uc, genie)
  blueprints/   opinionated PS accelerators:
                  lakehouse_medallion  Bronze/Silver/Gold DLT pipeline
                  uc_governance        PII column-masking + grants
                  perf_lab             skew/shuffle diagnosis + fixes
                  chaos_drills         day-2 resilience drills
  engagement/   the engine: model, plan, executor, state, verify, report
  finops.py     read-only cost/usage signals from system tables
  cli.py        one command per phase
engagements/    one folder per client (engagement.yaml + state.json + deliverables/)
```

## Lifecycle

```
engagement.yaml  ->  plan  ->  apply  ->  verify  ->  report
```

- **plan** — diff desired blueprint resources vs. recorded state → an approvable plan (no side effects)
- **apply** — execute the plan; **dry run by default**, `--yes` to mutate; idempotent + audited
- **verify** — run each success criterion as a read-only check
- **report** — render a client deliverable (plan + verification)

## Setup

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
# create .env with DATABRICKS_HOST and DATABRICKS_TOKEN (never commit it)
```

## Usage

```bash
PY=.venv/Scripts/python
$PY -m ps_platform blueprints
$PY -m ps_platform profiles                                     # list client workspaces
$PY -m ps_platform doctor  engagements/northwind-retail         # verify connectivity
$PY -m ps_platform discover --catalog main --schema northwind   # read-only assessment
$PY -m ps_platform plan    engagements/northwind-retail --live   # reconcile vs live workspace
$PY -m ps_platform apply   engagements/northwind-retail          # dry run
$PY -m ps_platform apply   engagements/northwind-retail --yes    # provisions in Databricks
$PY -m ps_platform verify  engagements/northwind-retail --strict # capture evidence, gate handover
$PY -m ps_platform destroy engagements/northwind-retail --yes    # tear down / rollback
$PY -m ps_platform report  engagements/northwind-retail
$PY -m ps_platform health      engagements/northwind-retail
$PY -m ps_platform genie-space engagements/northwind-retail       # provisions a Genie space
$PY -m ps_platform dashboard   engagements/northwind-retail       # publishes an AI/BI dashboard
$PY -m ps_platform poc         engagements/acme-retail-poc        # full POC in one shot
$PY -m ps_platform ask         "what were total fares per day last week?"
```

### AI Insight Engine

The platform doesn't just build the data — it *reasons about it*. After the Gold
layer exists, `insights` profiles it with analytical SQL (totals, top
region/category and their share, best/worst day, trend) and then calls a
Databricks-served foundation model **in-warehouse** via `ai_query` to write an
executive readout: headline, key findings, and recommendations — grounded strictly
in the computed numbers. No external API keys; the intelligence runs inside the
client's own workspace. The narrative is embedded in the report deliverable (a
highlighted callout) and generated automatically as part of `poc`. Falls back to
a deterministic templated summary if AI functions aren't enabled. It is also
**predictive**: `ai_forecast` projects the measure forward (e.g. next 7 days of
revenue with confidence bounds), surfaced both as an "Outlook" line in the
narrative and as an actual-vs-forecast overlay on the dashboard.

### POC-in-a-box

Hand the platform a client use-case brief and it builds an end-to-end proof of
concept. The brief → engagement mapping is done by Claude (pick blueprints,
schema, dimensions, PII fields, KPIs → `engagement.yaml`); the platform then
builds it deterministically. `poc <engagement>` runs the whole sequence in one
shot: **provision resources → Genie space → AI/BI dashboard → verify →
deliverable**. The finale is a *published Lakeview dashboard* (KPI counter +
revenue trend + revenue-by-category), a *Genie space* answering plain-English
questions, over *synthetic but client-flavored data* (`poc_synthetic` generates
realistic orders with regions, categories and a PII email column that
`uc_governance` masks). See the worked example in
`engagements/acme-retail-poc/` (`use-case.md` is the brief; `engagement.yaml` is
the mapping). Tear the whole thing down with `destroy --yes`.


### Client-ready deliverables

`report` assembles a polished engagement deliverable — executive summary,
requirements-to-criteria traceability, a "what we built" resource inventory,
verification evidence, cost impact, and an operations runbook for the client's
team — and writes it as **both** `report.md` and a styled, self-contained
`report.html` (no dependencies) that opens in any browser and prints straight to
PDF. A sample is checked in at
`engagements/northwind-retail/deliverables/sample-report.html`.

### Drift, evidence, and safe teardown

`plan --live` probes the actual workspace, not just the local state file: if a
resource was recorded as applied but has since been deleted or changed in the
workspace, the plan flags it **DRIFT** and `apply` recreates it (a re-run is
always safe and idempotent). `apply` is recovery-aware — state is recorded after
each action, so a mid-plan failure leaves a truthful state file plus a recovery
report, and re-running resumes the rest. `verify` evaluates each criterion's
*result* (not merely that the query ran), writes a client-ready
`verification-evidence.md` (SQL + returned rows + pass/fail), and with `--strict`
exits non-zero on any failure so it can gate a sign-off in CI. `destroy` reverses
the recorded resources (drop tables/functions, unbind masks, delete
notebooks/pipelines, drop the schema CASCADE) for teardown or rollback — dry-run
by default, `--yes` to execute.

### Multi-client connection profiles

One platform, many client workspaces. A **profile** names a target workspace and
how to authenticate to it — PAT, service-principal OAuth (M2M), or an existing
`~/.databrickscfg` profile. Profiles live in a gitignored `profiles.yml` (copy
`profiles.example.yml`) and never contain secrets: they reference the *names* of
environment variables that hold the tokens, so credentials stay in `.env` / the
shell and out of git. An engagement picks its target with:

```yaml
connection:
  profile: acme        # a profile in profiles.yml; omit to use the .env default
```

Every engagement command then transparently targets that workspace. Verify any
target before running with `doctor` (prints host + authenticated identity), and
list configured targets with `profiles`.

`discover` is the opening move of an engagement: a read-only scan of a client
catalog/schema that inventories tables (size, file count, last-modified),
detects anti-patterns — unmasked PII columns, small-file problems, unpartitioned
large tables, stale/undocumented tables, wasteful all-purpose compute spend —
and emits a ranked, client-ready assessment report that recommends which
blueprints would remediate each finding. It closes the loop with the engine:
`discover` finds unmasked PII → recommends `uc_governance` → `apply` masks it →
re-running `discover` clears the finding. Add `--ai` to upgrade PII detection
from column-name matching to **semantic classification** (`ai_classify` reads
the column *contents*) — it catches PII in innocuously-named columns (a `notes`
field full of emails, a `ref` column of phone numbers) that name matching misses
entirely.

`genie-space` creates (or idempotently updates) a Genie space scoped to the
engagement's Gold tables and records its id in the engagement's `state.json` —
no manual UI clicks. Run it *after* `apply --yes`, since Genie validates that
the tables exist at creation time. Configure the tables under
`config.genie.tables` in `engagement.yaml` (defaults to
`<catalog>.<schema>.gold_daily_revenue`).

`ask` needs `GENIE_SPACE_ID` in `.env` (the space id printed by `genie-space`,
also visible in a Genie space URL `/genie/rooms/<SPACE_ID>`). Secrets live only
in the gitignored `.env`; state and audit logs live under each engagement folder.
