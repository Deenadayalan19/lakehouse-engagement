"""Unity Catalog table lineage — read from `system.access.table_lineage`.

Read-only. Produces the data-flow edges touching an engagement's schema and
renders them as a Mermaid graph (GitHub renders it natively) plus a text list —
a governance artifact for the deliverable.
"""
from __future__ import annotations

import re

from .drivers.sql import run_sql


def table_lineage(catalog: str, schema: str) -> list[tuple[str, str]]:
    """Distinct (source_fqn -> target_fqn) edges touching `catalog.schema`."""
    sql = (
        "SELECT DISTINCT source_table_full_name, target_table_full_name "
        "FROM system.access.table_lineage "
        f"WHERE (source_table_schema = '{schema}' OR target_table_schema = '{schema}') "
        "AND source_table_full_name IS NOT NULL "
        "AND target_table_full_name IS NOT NULL "
        "ORDER BY 1, 2"
    )
    try:
        return [(r[0], r[1]) for r in run_sql(sql).rows]
    except Exception:  # noqa: BLE001
        return []


def _node_id(fqn: str) -> str:
    return "n_" + re.sub(r"[^0-9a-zA-Z]", "_", fqn)


def _short(fqn: str) -> str:
    parts = fqn.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else fqn


def render_markdown(catalog: str, schema: str, edges: list[tuple[str, str]]) -> str:
    scope = f"{catalog}.{schema}"
    lines = [f"# Data Lineage — `{scope}`", ""]
    if not edges:
        lines += ["No lineage recorded for this schema yet.", "",
                  "_Lineage appears in `system.access.table_lineage` after tables are "
                  "read/written by jobs or queries._"]
        return "\n".join(lines) + "\n"

    nodes = {n for e in edges for n in e}
    lines += ["```mermaid", "graph LR"]
    for n in sorted(nodes):
        inside = "**in-scope**" if f".{schema}." in f".{n}." else ""
        label = _short(n) + (f" ({inside})" if inside else "")
        lines.append(f'  {_node_id(n)}["{label}"]')
    for src, tgt in edges:
        lines.append(f"  {_node_id(src)} --> {_node_id(tgt)}")
    lines += ["```", "", "## Edges", ""]
    for src, tgt in edges:
        lines.append(f"- `{src}` -> `{tgt}`")
    lines.append("")
    return "\n".join(lines)
