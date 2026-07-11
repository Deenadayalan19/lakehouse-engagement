"""Read-only inventory of a catalog/schema via information_schema + DESCRIBE DETAIL.

Every query here is read-only. Physical stats (file count, size, last-modified)
come from ``DESCRIBE DETAIL``, which is per-table and can be slow on large
estates, so the scan is capped and degrades gracefully — a table we can't measure
still appears, just without physical stats.
"""
from __future__ import annotations

from datetime import datetime, timezone

from ..drivers.sql import run_sql
from .model import ColumnInfo, TableInfo

MAX_TABLES = 250   # safety cap so a huge estate can't run away with warehouse time


def _q(value: str) -> str:
    """Escape a single-quoted SQL literal."""
    return value.replace("'", "''")


def list_schemas(catalog: str) -> list[str]:
    res = run_sql(
        f"SELECT schema_name FROM {catalog}.information_schema.schemata "
        f"WHERE schema_name <> 'information_schema' ORDER BY schema_name"
    )
    return [r[0] for r in res.rows]


def _list_tables(catalog: str, schema: str | None) -> list[tuple[str, str, str, str | None]]:
    where = "table_schema <> 'information_schema'"
    if schema:
        where = f"table_schema = '{_q(schema)}'"
    res = run_sql(
        f"SELECT table_schema, table_name, table_type, comment "
        f"FROM {catalog}.information_schema.tables "
        f"WHERE {where} ORDER BY table_schema, table_name"
    )
    return [(r[0], r[1], r[2], r[3]) for r in res.rows]


def _columns(catalog: str, schema: str, table: str) -> list[ColumnInfo]:
    try:
        res = run_sql(
            f"SELECT column_name, full_data_type "
            f"FROM {catalog}.information_schema.columns "
            f"WHERE table_schema = '{_q(schema)}' AND table_name = '{_q(table)}' "
            f"ORDER BY ordinal_position"
        )
        return [ColumnInfo(name=r[0], data_type=r[1]) for r in res.rows]
    except Exception:  # noqa: BLE001
        return []


def _describe_detail(fqn: str) -> dict:
    """Physical stats via DESCRIBE DETAIL; empty dict if unavailable (e.g. a view)."""
    try:
        res = run_sql(f"DESCRIBE DETAIL {fqn}")
        if not res.rows:
            return {}
        return dict(zip(res.columns, res.rows[0]))
    except Exception:  # noqa: BLE001
        return {}


def _to_int(v) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _to_dt(v) -> datetime | None:
    if not v:
        return None
    try:
        s = str(v).replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _to_list(v) -> list[str]:
    if isinstance(v, list):
        return [str(x) for x in v]
    if isinstance(v, str) and v.strip().startswith("["):
        import json
        try:
            return [str(x) for x in json.loads(v)]
        except Exception:  # noqa: BLE001
            return []
    return []


def scan(catalog: str, schema: str | None = None) -> tuple[list[TableInfo], list[str]]:
    """Inventory a catalog (optionally one schema). Returns (tables, scan_notes)."""
    notes: list[str] = []
    raw = _list_tables(catalog, schema)
    if len(raw) > MAX_TABLES:
        notes.append(f"Estate has {len(raw)} tables; scanned the first {MAX_TABLES}.")
        raw = raw[:MAX_TABLES]

    tables: list[TableInfo] = []
    for sch, name, ttype, comment in raw:
        t = TableInfo(catalog=catalog, schema=sch, name=name,
                      table_type=ttype or "MANAGED", comment=comment)
        t.columns = _columns(catalog, sch, name)
        if (ttype or "").upper() != "VIEW":
            d = _describe_detail(t.fqn)
            t.num_files = _to_int(d.get("numFiles"))
            t.size_bytes = _to_int(d.get("sizeInBytes"))
            t.last_modified = _to_dt(d.get("lastModified"))
            t.partition_columns = _to_list(d.get("partitionColumns"))
            t.clustering_columns = _to_list(d.get("clusteringColumns"))
        tables.append(t)
    return tables, notes
