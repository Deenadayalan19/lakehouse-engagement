---
name: extend-platform
description: Add a new capability to the platform by writing a new blueprint (and driver if a new resource kind or Databricks API is needed). Use for "add a new blueprint/accelerator/capability", "support X in the platform", "extend the platform", "create a monitoring/vector-search/etc capability".
---

# Extend the platform (add a capability)

A PS team's value is *growing* the platform. Capabilities are **blueprints**; this
skill is how you add one. Keep mechanics in code (tested), not in prose.

## Add a blueprint (the common case)
1. Copy `templates/blueprint.py` to `ps_platform/blueprints/<name>.py`.
2. Subclass `Blueprint`; implement `resources(e)` -> list[`Resource`] and
   `success_criteria(e)` -> list[`SuccessCriterion`]; call `register(<Name>())`.
3. Import it in `ps_platform/blueprints/__init__.py` (registration).
4. Add it to an engagement's `blueprints:` and run `plan` (offline) to eyeball it.

### Resource id prefixes — they drive drift + teardown
Use a prefixed id: `schema:`, `notebook:`, `pipeline:`, `table:`, `function:`,
`mask:`, `grant:`. The prefix is how `engagement/drift.py` probes live existence
and how `executor.py` tears the resource down. Reuse existing prefixes when you can.

### Adding a NEW resource kind (not one of the above)
Wire it in three places so the whole lifecycle works:
- `engagement/executor.py::_dispatch` — how to CREATE it.
- `engagement/drift.py::exists` — how to PROBE it (read-only) for `plan --live`.
- `engagement/executor.py::_teardown` — how to REVERSE it for `destroy`.

## Add a driver (new Databricks SDK surface)
Put a thin adapter in `ps_platform/drivers/<area>.py` (see `dashboards.py`,
`genie.py` as models). Keep SDK specifics out of blueprints. **Before calling an
unfamiliar SDK/AI API, read `references/databricks-cookbook.md`** — it has the
reverse-engineered, verified formats (Genie space, Lakeview widgets, ai_query /
ai_forecast / ai_classify) that are easy to get subtly wrong.

## Test
Everything except `apply` is offline: `plan` renders without live credentials.
Import-check the package, then run `plan <eng>` to validate the new resources.

See `CLAUDE.md` for architecture and the full gotcha list.
