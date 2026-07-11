"""Read-only Unity Catalog introspection (used by the planner to detect drift)."""
from __future__ import annotations

from .connection import get_client


def list_catalogs() -> list[str]:
    return [c.name for c in get_client().catalogs.list()]


def list_schemas(catalog: str) -> list[str]:
    return [s.name for s in get_client().schemas.list(catalog_name=catalog)]


def schema_exists(catalog: str, schema: str) -> bool:
    try:
        return schema in list_schemas(catalog)
    except Exception:
        return False


def list_tables(catalog: str, schema: str) -> list[str]:
    return [t.name for t in get_client().tables.list(catalog_name=catalog,
                                                     schema_name=schema)]
