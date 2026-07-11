"""Run SQL against a serverless SQL warehouse via the Statement Execution API."""
from __future__ import annotations

import os
from dataclasses import dataclass

from databricks.sdk.service.sql import StatementState

from .connection import get_client, load_env


@dataclass
class SqlResult:
    columns: list[str]
    rows: list[list]

    def __str__(self) -> str:
        if not self.columns:
            return "(no rows)"
        widths = [len(c) for c in self.columns]
        for r in self.rows:
            for i, v in enumerate(r):
                widths[i] = max(widths[i], len(str(v)))
        head = " | ".join(c.ljust(widths[i]) for i, c in enumerate(self.columns))
        sep = "-+-".join("-" * w for w in widths)
        body = "\n".join(
            " | ".join(str(v).ljust(widths[i]) for i, v in enumerate(r))
            for r in self.rows
        )
        return f"{head}\n{sep}\n{body}"


def default_warehouse_id() -> str:
    load_env()
    if os.environ.get("WAREHOUSE_ID"):
        return os.environ["WAREHOUSE_ID"]
    for wh in get_client().warehouses.list():
        return wh.id
    raise RuntimeError("No SQL warehouse available in this workspace.")


def run_sql(statement: str, warehouse_id: str | None = None) -> SqlResult:
    """Execute a SQL statement and return columns + rows (waits for completion)."""
    w = get_client()
    wid = warehouse_id or default_warehouse_id()
    resp = w.statement_execution.execute_statement(
        statement=statement, warehouse_id=wid, wait_timeout="50s"
    )
    if resp.status.state != StatementState.SUCCEEDED:
        msg = resp.status.error.message if resp.status.error else resp.status.state
        raise RuntimeError(f"SQL failed ({resp.status.state}): {msg}")
    schema = resp.manifest.schema if resp.manifest else None
    columns = [c.name for c in schema.columns] if schema and schema.columns else []
    data = resp.result.data_array if resp.result and resp.result.data_array else []
    return SqlResult(columns=columns, rows=[list(r) for r in data])
