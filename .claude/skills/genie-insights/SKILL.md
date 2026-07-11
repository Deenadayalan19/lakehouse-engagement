---
name: genie-insights
description: Add the AI layer over the Gold data — a Genie space for natural-language Q&A, plus AI-generated executive insights and an ai_forecast projection, all using Databricks-native AI in-warehouse. Use for "Genie", "ask questions in plain English", "AI insights", "executive narrative", "forecast".
---

# Genie + AI insights (Databricks-native AI)

All intelligence runs inside the client's own workspace — no external keys.

## Genie — natural-language Q&A
- `python -m ps_platform genie-space <eng>` creates/updates a Genie space over the
  engagement's Gold tables (`config.genie.tables`); records the id in `state.json`.
- `python -m ps_platform ask "<question>"` needs `GENIE_SPACE_ID` in `.env`.
- Driver: `drivers/genie.py`. `serialized_space` =
  `{"version":2,"data_sources":{"tables":[{"identifier":"cat.sch.tbl"}]}}`.

## AI insights + forecast
- `python -m ps_platform insights <eng>` profiles the Gold table, then has a
  foundation model write an executive narrative (headline / findings /
  recommendations) grounded ONLY in the computed numbers, plus an `ai_forecast`
  "Outlook". Embedded in the `report` deliverable.
- Modules: `insights/gather.py` (SQL profile), `insights/forecast.py`
  (`ai_forecast`), `insights/narrate.py` (`ai_query`).

## Gotchas (important)
- **Model choice**: `ai_query` / `ai_classify` need a **batch-capable** model —
  `databricks-meta-llama-3-3-70b-instruct` or gpt-oss. The **Claude endpoints
  (`databricks-claude-*`) are chat-only and will error** for batch inference.
- **Genie tables must EXIST at create time** — run `genie-space` AFTER `apply`
  builds the Gold layer, or it fails. No `delete_space`; use `trash_space`.
- **`ai_forecast`** signature: `ai_forecast(TABLE(obs), horizon => '<end-date>',
  time_col => 'ds', value_col => 'y')` -> `ds, y_forecast, y_upper, y_lower`.
  `horizon` is an end-DATE string, not a number of steps.
- Never invent numbers — insights/forecast must come from the built data.

See `CLAUDE.md` and the `extend-platform` cookbook for the full API details.
