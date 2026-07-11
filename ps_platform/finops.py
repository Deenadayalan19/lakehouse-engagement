"""FinOps: read-only cost & usage signals from the Unity Catalog system tables.

Day-2 operations for a PS engagement — degrades gracefully when the workspace
tier does not expose the ``system.billing`` schema.
"""
from __future__ import annotations

_USAGE_BY_SKU = """
SELECT sku_name,
       round(sum(usage_quantity), 2) AS quantity,
       count(*)                       AS records
FROM system.billing.usage
WHERE usage_date >= date_add(current_date(), -14)
GROUP BY sku_name
ORDER BY quantity DESC
LIMIT 15
"""

_DAILY = """
SELECT usage_date,
       round(sum(usage_quantity), 2) AS quantity
FROM system.billing.usage
WHERE usage_date >= date_add(current_date(), -14)
GROUP BY usage_date
ORDER BY usage_date DESC
"""


def cost_summary() -> str:
    """Return a human-readable 14-day usage summary, or a graceful notice."""
    from .drivers.sql import run_sql
    try:
        by_sku = run_sql(_USAGE_BY_SKU)
        daily = run_sql(_DAILY)
    except Exception as e:  # noqa: BLE001
        return ("Cost data unavailable — system.billing.usage is not accessible "
                f"on this workspace tier.\n  ({e})")
    return ("=== Usage by SKU (last 14 days) ===\n"
            f"{by_sku}\n\n"
            "=== Daily usage (last 14 days) ===\n"
            f"{daily}")
