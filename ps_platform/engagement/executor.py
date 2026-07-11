"""Executor: apply (or tear down) a Plan against the workspace, safely & audited.

``dry_run=True`` is the default for both apply and destroy — nothing is touched.
Apply is recovery-aware: state is recorded after each successful action, so a
mid-plan failure leaves a truthful state file and a clear recovery report rather
than a silent half-built engagement. ``destroy`` reverses recorded resources for
teardown or rollback.
"""
from __future__ import annotations

from .model import Engagement, Resource
from .plan import Plan, Change
from .state import EngagementState


def _dispatch(resource: Resource) -> None:
    """Map a resource to the driver call that materialises it. Lazy imports so
    planning/reporting never require live credentials."""
    kind, p = resource.kind, resource.params
    if kind == "create_schema":
        from ..drivers.sql import run_sql
        run_sql(f"CREATE SCHEMA IF NOT EXISTS {p['catalog']}.{p['schema']}")
    elif kind == "deploy_notebook":
        from ..drivers.workspace import upload_notebook
        upload_notebook(p["path"], p["source"])
    elif kind == "create_pipeline":
        from ..drivers.pipelines import create_dlt_pipeline, run_pipeline
        info = create_dlt_pipeline(p["name"], p["notebook_path"],
                                   p["catalog"], p["schema"])
        print(f"    created pipeline {info.pipeline_id}")
        if p.get("run", True):
            print("    running pipeline (a few minutes) ...")
            print(f"    pipeline finished: {run_pipeline(info.pipeline_id, timeout_s=900)}")
    elif kind == "create_monitor":
        from ..drivers.monitoring import ensure_monitor
        from ..drivers.sql import default_warehouse_id
        info = ensure_monitor(p["table"], p["output_schema"], p["assets_dir"],
                              warehouse_id=default_warehouse_id())
        print(f"    monitor on {info.table} (status {info.status})")
    elif kind in ("run_sql", "apply_grant"):
        from ..drivers.sql import run_sql
        run_sql(p["statement"])
    else:
        raise NotImplementedError(f"No driver for resource kind '{kind}'")


def apply(
    plan: Plan,
    engagement: Engagement,
    state: EngagementState,
    dry_run: bool = True,
) -> None:
    """Execute the mutating actions of a plan (or preview them if dry_run).

    On a mid-plan failure, already-applied actions stay recorded in state and a
    recovery summary is printed; re-running apply is safe (it resumes the rest).
    """
    if dry_run:
        print("DRY RUN - nothing will be created. Plan preview:\n")
        print(plan.render())
        print("\nRe-run with --yes to apply.")
        return

    todo = [a for a in plan.actions if a.change is not Change.NOOP]
    # Adopt resources that already exist in the workspace but aren't yet tracked.
    for a in plan.actions:
        if a.change is Change.NOOP and a.note.startswith("already exists"):
            state.record(a.resource.id, a.resource.params)
            state.audit(f"ADOPT {a.resource.kind} {a.resource.id}")

    done: list[str] = []
    for i, action in enumerate(todo):
        r = action.resource
        tag = "RECREATE" if action.drift else action.change.value
        print(f"[{tag}] {r.kind} {r.id}")
        try:
            _dispatch(r)
        except Exception as ex:  # noqa: BLE001
            state.audit(f"FAILED {r.kind} {r.id} — {ex}")
            _recovery_report(done, todo[i:], r, ex)
            raise
        state.record(r.id, r.params)
        state.audit(f"{tag} {r.kind} {r.id} — {r.reason}")
        done.append(r.id)
    print(f"Apply complete: {len(done)} applied. State + audit updated.")


def _recovery_report(done: list[str], remaining: list, failed: Resource, ex: Exception) -> None:
    print("\n--- APPLY FAILED — RECOVERY REPORT ---")
    print(f"  Failed on: {failed.kind} {failed.id}")
    print(f"  Error: {str(ex)[:200]}")
    print(f"  Applied OK ({len(done)}): {', '.join(done) or 'none'}")
    pending = [a.resource.id for a in remaining[1:]]
    print(f"  Not attempted ({len(pending)}): {', '.join(pending) or 'none'}")
    print("  State reflects only applied resources. Fix the cause and re-run "
          "`apply --yes` to resume, or `destroy --yes` to tear down.")


# --------------------------------------------------------------------------- #
# Teardown / rollback
# --------------------------------------------------------------------------- #

def _teardown(resource_id: str, params: dict) -> str:
    """Reverse a single recorded resource. Returns a short status string."""
    kind, _, rest = resource_id.partition(":")
    if kind == "schema":
        from ..drivers.sql import run_sql
        run_sql(f"DROP SCHEMA IF EXISTS {params['catalog']}.{params['schema']} CASCADE")
        return "schema dropped (CASCADE)"
    if kind == "notebook":
        from ..drivers.workspace import delete_notebook
        delete_notebook(params.get("path", rest))
        return "notebook deleted"
    if kind == "pipeline":
        from ..drivers.pipelines import delete_pipeline
        return "pipeline deleted" if delete_pipeline(params.get("name", rest)) else "pipeline absent"
    if kind == "table":
        from ..drivers.sql import run_sql
        run_sql(f"DROP TABLE IF EXISTS {rest}")
        return "table dropped"
    if kind == "function":
        from ..drivers.sql import run_sql
        run_sql(f"DROP FUNCTION IF EXISTS {rest}")
        return "function dropped"
    if kind == "mask":
        # rest = catalog.schema.table.column -> drop the mask binding
        cat, sch, tbl, col = rest.split(".", 3)
        from ..drivers.sql import run_sql
        run_sql(f"ALTER TABLE {cat}.{sch}.{tbl} ALTER COLUMN {col} DROP MASK")
        return "mask unbound"
    if kind == "monitor":
        from ..drivers.monitoring import delete_monitor
        return "monitor deleted" if delete_monitor(rest) else "monitor absent"
    return "skipped (not reversible)"


_SPECIAL_KEYS = ("genie_space", "dashboard", "forecast_table")


def _teardown_special(state: EngagementState) -> None:
    """Tear down non-Resource artifacts recorded under special state keys."""
    dash = state.resources.get("dashboard")
    if dash and dash.get("dashboard_id"):
        try:
            from ..drivers.dashboards import trash_dashboard
            trash_dashboard(dash["dashboard_id"])
            print(f"[DESTROY] dashboard {dash['dashboard_id']}: trashed")
            state.audit(f"DESTROY dashboard {dash['dashboard_id']}")
        except Exception as ex:  # noqa: BLE001
            print(f"[DESTROY] dashboard: FAILED — {str(ex)[:120]}")
        state.resources.pop("dashboard", None); state.save()
    # forecast table lives in the engagement schema; schema CASCADE drops it.
    state.resources.pop("forecast_table", None)
    genie = state.resources.get("genie_space")
    if genie and genie.get("space_id"):
        try:
            from ..drivers.connection import get_client
            get_client().genie.trash_space(genie["space_id"])
            print(f"[DESTROY] genie space {genie['space_id']}: trashed")
            state.audit(f"DESTROY genie_space {genie['space_id']}")
        except Exception as ex:  # noqa: BLE001
            print(f"[DESTROY] genie space: FAILED — {str(ex)[:120]}")
        state.resources.pop("genie_space", None); state.save()


def destroy(engagement: Engagement, state: EngagementState, dry_run: bool = True) -> None:
    """Reverse recorded resources (teardown / rollback). Dropped in reverse order
    so dependents go before their schema. Dropping a schema is CASCADE."""
    recorded = [(rid, p) for rid, p in state.resources.items()
                if rid not in _SPECIAL_KEYS]
    specials = [k for k in _SPECIAL_KEYS if state.resources.get(k)]
    if not recorded and not specials:
        print("Nothing to destroy — no recorded resources.")
        return

    # Reverse creation order; drop the schema last (it CASCADEs everything).
    ordered = list(reversed(recorded))
    ordered.sort(key=lambda kv: kv[0].startswith("schema:"))

    if dry_run:
        print(f"DRY RUN - would destroy {len(ordered) + len(specials)} artifacts "
              f"for {engagement.client}:")
        for rid, _ in ordered:
            print(f"  - {rid}")
        for k in specials:
            print(f"  - {k}")
        print("\nRe-run with --yes to tear down.")
        return

    _teardown_special(state)
    for rid, params in ordered:
        try:
            status = _teardown(rid, params)
            print(f"[DESTROY] {rid}: {status}")
            state.audit(f"DESTROY {rid} — {status}")
            state.resources.pop(rid, None)
            state.save()
        except Exception as ex:  # noqa: BLE001
            print(f"[DESTROY] {rid}: FAILED — {str(ex)[:160]}")
            state.audit(f"DESTROY FAILED {rid} — {ex}")
    print("Teardown complete. State updated.")
