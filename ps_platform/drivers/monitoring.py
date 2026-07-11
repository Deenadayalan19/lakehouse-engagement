"""Lakehouse Monitoring — data-quality profiling + drift on a table.

Thin adapter over `w.quality_monitors`. Creating a monitor makes Databricks
generate profile/drift metric tables and a monitoring dashboard, refreshed on
demand or on a schedule. We use a SNAPSHOT monitor (works on any table, no
timestamp/prediction columns required).
"""
from __future__ import annotations

from dataclasses import dataclass

from databricks.sdk.service.catalog import MonitorSnapshot

from .connection import get_client


@dataclass
class MonitorInfo:
    table: str
    status: str
    dashboard_id: str | None


def monitor_exists(table_full_name: str) -> bool | None:
    """True/False if the table has a monitor; None if undeterminable."""
    try:
        get_client().quality_monitors.get(table_full_name)
        return True
    except Exception as ex:  # noqa: BLE001
        s = str(ex).lower()
        if "does not exist" in s or "not found" in s or "no monitor" in s:
            return False
        return None


def ensure_monitor(table_full_name: str, output_schema: str, assets_dir: str,
                   warehouse_id: str | None = None) -> MonitorInfo:
    """Create (or return the existing) snapshot monitor on `table_full_name`."""
    w = get_client()
    if monitor_exists(table_full_name):
        m = w.quality_monitors.get(table_full_name)
    else:
        m = w.quality_monitors.create(
            table_name=table_full_name,
            output_schema_name=output_schema,
            assets_dir=assets_dir,
            snapshot=MonitorSnapshot(),
            warehouse_id=warehouse_id,
        )
    return MonitorInfo(table=table_full_name,
                       status=str(getattr(m, "status", "")),
                       dashboard_id=getattr(m, "dashboard_id", None))


def delete_monitor(table_full_name: str) -> bool:
    """Remove the monitor (its metric tables/dashboard). True if deleted."""
    try:
        get_client().quality_monitors.delete(table_full_name)
        return True
    except Exception:  # noqa: BLE001
        return False
