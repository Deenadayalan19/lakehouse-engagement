"""Live existence probes — does a desired resource actually exist in the workspace?

The planner uses these to detect drift: state.json may claim a resource was
created, but if someone deleted it in the workspace the plan must notice and
offer to recreate it. Every probe is read-only and returns:
    True  -> present, False -> absent, None -> couldn't determine (treat as unknown).
Unknowns never cause destructive decisions; the planner falls back to state.
"""
from __future__ import annotations

from .model import Resource


def _split(resource: Resource) -> tuple[str, str]:
    kind, _, rest = resource.id.partition(":")
    return kind, rest


def _notebook_exists(path: str) -> bool | None:
    try:
        from ..drivers.connection import get_client
        get_client().workspace.get_status(path)
        return True
    except Exception as ex:  # noqa: BLE001
        return False if "not exist" in str(ex).lower() or "not found" in str(ex).lower() else None


def _pipeline_exists(name: str) -> bool | None:
    try:
        from ..drivers.connection import get_client
        for p in get_client().pipelines.list_pipelines(filter=f"name LIKE '{name}'"):
            if p.name == name:
                return True
        return False
    except Exception:  # noqa: BLE001
        return None


def _schema_exists(catalog: str, schema: str) -> bool | None:
    try:
        from ..drivers.uc import schema_exists
        return schema_exists(catalog, schema)
    except Exception:  # noqa: BLE001
        return None


def _sql_exists(query: str) -> bool | None:
    try:
        from ..drivers.sql import run_sql
        return len(run_sql(query).rows) > 0
    except Exception:  # noqa: BLE001
        return None


def _table_exists(fqn: str) -> bool | None:
    cat, sch, tbl = fqn.split(".", 2)
    return _sql_exists(
        f"SELECT 1 FROM {cat}.information_schema.tables "
        f"WHERE table_schema='{sch}' AND table_name='{tbl}'")


def _function_exists(fqn: str) -> bool | None:
    cat, sch, fn = fqn.split(".", 2)
    return _sql_exists(
        f"SELECT 1 FROM {cat}.information_schema.routines "
        f"WHERE routine_schema='{sch}' AND routine_name='{fn}'")


def _mask_exists(spec: str) -> bool | None:
    # spec = catalog.schema.table.column
    cat, sch, tbl, col = spec.split(".", 3)
    return _sql_exists(
        f"SELECT 1 FROM {cat}.information_schema.column_masks "
        f"WHERE table_schema='{sch}' AND table_name='{tbl}' AND column_name='{col}'")


def exists(resource: Resource) -> bool | None:
    """Best-effort: is this resource present in the target workspace right now?"""
    kind, rest = _split(resource)
    try:
        if kind == "schema":
            return _schema_exists(resource.params["catalog"], resource.params["schema"])
        if kind == "notebook":
            return _notebook_exists(resource.params.get("path", rest))
        if kind == "pipeline":
            return _pipeline_exists(resource.params.get("name", rest))
        if kind == "table":
            return _table_exists(rest)
        if kind == "function":
            return _function_exists(rest)
        if kind == "mask":
            return _mask_exists(rest)
        if kind == "monitor":
            from ..drivers.monitoring import monitor_exists
            return monitor_exists(rest)
        # grants and anything else aren't cheaply probeable -> unknown
        return None
    except Exception:  # noqa: BLE001
        return None
