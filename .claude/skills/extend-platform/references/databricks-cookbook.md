# Databricks API cookbook (verified, reverse-engineered)

These formats are easy to get subtly wrong — the API accepts bad input and then
misbehaves silently. Use these exact shapes. Read before touching the relevant SDK.

## Genie space (`w.genie.create_space`)
```python
serialized_space = {"version": 2,
    "data_sources": {"tables": [{"identifier": "cat.sch.tbl"}]}}
w.genie.create_space(warehouse_id, serialized_space=json.dumps(serialized_space),
                     title=..., description=...)
```
- Tables must EXIST at create time or it errors. `version` 1 or 2.
- Update in place with `update_space(space_id, serialized_space=..., ...)`.
- No `delete_space` — use `trash_space(space_id)`. List via `list_spaces().spaces`.

## Lakeview dashboard (`w.lakeview.create` / `.publish`)
`create`/`publish` SUCCEED even when widgets are malformed — they then render
EMPTY. The verified widget shape (matches a real databricks/tmm dashboard):
```json
{"widget": {"name": "w1",
  "queries": [{"name": "main_query", "query": {"datasetName": "ds",
    "fields": [{"name": "day", "expression": "`day`"},
               {"name": "sum(revenue)", "expression": "SUM(`revenue`)"}],
    "disaggregated": false}}],
  "spec": {"version": 3, "widgetType": "line",
    "frame": {"showTitle": true, "title": "Revenue"},
    "encodings": {
      "x": {"fieldName": "day", "scale": {"type": "temporal"}, "displayName": "day"},
      "y": {"fieldName": "sum(revenue)", "scale": {"type": "quantitative"}, "displayName": "revenue"}}}},
 "position": {"x": 0, "y": 0, "width": 4, "height": 6}}
```
Rules that matter (getting any wrong -> empty widget):
- query MUST be named `main_query`;
- field `name` MIRRORS its expression (`SUM(\`revenue\`)` -> `"sum(revenue)"`);
  the encoding `fieldName` must equal that name (bare "x"/"y" render blank);
- `counter` = spec **version 2** (`encodings.value.fieldName`); `line`/`bar` =
  **version 3** (`encodings.x/.y`, `scale.type` temporal|categorical|quantitative;
  optional `color` for series);
- datasets: `queryLines` (array) or `query` (string) both work;
- **publish with `embed_credentials=True` + `warehouse_id`** or the published view
  is blank. Published URL: `{host}/dashboardsv3/{id}/published`. Delete: `trash(id)`.

## AI SQL functions (in-warehouse, via `run_sql`)
- `ai_query('<model>', '<prompt>')` — text generation. Model MUST be
  batch-capable: `databricks-meta-llama-3-3-70b-instruct` or `databricks-gpt-oss-*`.
  **Claude endpoints (`databricks-claude-*`) are chat-only — they ERROR for batch.**
  Escape single quotes in the prompt (`'` -> `''`).
- `ai_forecast(TABLE(<obs with ds,y>), horizon => '<END-DATE-STRING>',
  time_col => 'ds', value_col => 'y')` -> columns `ds, y_forecast, y_upper, y_lower`.
  `horizon` is an END DATE string (compute `max(date)+N` in Python), not a count.
- `ai_classify(value, array('cat1','cat2',...))` -> best category string. Used for
  semantic PII in discovery. `ai_extract`, `ai_analyze_sentiment` also available.

## Other confirmed-available surfaces (for future capabilities)
- Lakehouse Monitoring: `w.quality_monitors` (profile/drift + auto dashboard).
- Lineage: `system.access.table_lineage` (source/target schema+table columns).
- Cost: `system.billing.usage`; query history: `system.query`; jobs/pipelines:
  `system.lakeflow`. Jobs/Workflows: `w.jobs.create(...)` with schedule + retries.
