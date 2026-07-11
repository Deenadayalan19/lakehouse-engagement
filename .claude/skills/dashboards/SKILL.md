---
name: dashboards
description: Build executive dashboards over the Gold layer — Databricks AI/BI (Lakeview) dashboards and self-contained offline HTML dashboards, with KPI cards, trend lines, category bars and an AI forecast overlay. Use for "create a dashboard", "visualize revenue", "executive view", "charts".
---

# Dashboards

Two complementary surfaces — pick based on the audience.

| | `dashboard` (Lakeview AI/BI) | `visual` (HTML) |
|---|---|---|
| Lives | in the client's Databricks workspace | a standalone `.html` file |
| Pros | live, shareable, native | opens anywhere, no login, offline |
| Needs | Databricks login to view | nothing |
| Use when | client wants it in-platform | quick proof / email / can't verify Lakeview |

Commands: `python -m ps_platform dashboard <eng>` and `... visual <eng>`.
Both read `config.dashboard` (`date_col`, `measure_col`, `category_col`, `table`).
Drivers: `drivers/dashboards.py` (Lakeview) and `engagement/visual_dashboard.py` (SVG).

## Widgets built
KPI counter (total), trend line, category bar, and — when a forecast table exists
— an actual-vs-forecast overlay (see the `genie-insights` skill for `ai_forecast`).

## CRITICAL Lakeview gotcha (this silently renders EMPTY)
`create`/`publish` SUCCEED even when widgets are malformed — they then show empty
"select a field" boxes. To render:
- the query must be named **`main_query`**;
- each field `name` must MIRROR its expression: `SUM(\`revenue\`)` -> name
  `"sum(revenue)"`; the encoding `fieldName` must equal that name (bare names like
  "x"/"y" render blank);
- `counter` = spec **version 2** (`encodings.value`); `line`/`bar` = **version 3**
  (`encodings.x/.y` with `scale.type` temporal|categorical|quantitative);
- **publish with `embed_credentials=True` + `warehouse_id`** or the published view
  is blank for viewers.
The verified format is captured in the `extend-platform` reference cookbook.

## Verifying render
You can't screenshot a Databricks-hosted dashboard without the user's login. The
HTML dashboard IS verifiable (screenshot the local file). When in doubt, ship the
HTML one and ask the user to confirm the Lakeview one.

See `CLAUDE.md`.
