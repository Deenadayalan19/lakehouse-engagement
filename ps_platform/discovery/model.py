"""Data model for a workspace assessment."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


# Severity ordering used for ranking findings (higher = more urgent).
SEVERITY_RANK = {"HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}


@dataclass
class ColumnInfo:
    name: str
    data_type: str


@dataclass
class TableInfo:
    """A single table, as measured during inventory (best-effort)."""
    catalog: str
    schema: str
    name: str
    table_type: str = "MANAGED"          # MANAGED | EXTERNAL | VIEW
    comment: str | None = None
    columns: list[ColumnInfo] = field(default_factory=list)
    num_files: int | None = None
    size_bytes: int | None = None
    last_modified: datetime | None = None
    partition_columns: list[str] = field(default_factory=list)
    clustering_columns: list[str] = field(default_factory=list)

    @property
    def fqn(self) -> str:
        return f"{self.catalog}.{self.schema}.{self.name}"

    @property
    def is_system(self) -> bool:
        """Pipeline/engine-managed objects that aren't client-owned assets."""
        n = self.name.lower()
        return n.startswith("__") or n.startswith("event_log_") or n.startswith("_sqldf")

    @property
    def avg_file_mb(self) -> float | None:
        if not self.num_files or not self.size_bytes:
            return None
        return self.size_bytes / self.num_files / (1024 * 1024)


@dataclass
class Finding:
    """One detected issue, tied to a remediating blueprint for traceability."""
    severity: str                        # HIGH | MEDIUM | LOW | INFO
    category: str                        # governance | performance | cost | hygiene
    obj: str                             # the object the finding is about (fqn, column, SKU...)
    detail: str                          # what's wrong
    recommendation: str                  # what to do about it
    blueprint: str | None = None         # blueprint that would remediate it, if any

    @property
    def rank(self) -> int:
        return SEVERITY_RANK.get(self.severity, 0)


@dataclass
class Assessment:
    scope: str                           # e.g. "main.northwind" or "main.*"
    tables: list[TableInfo] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    cost_note: str | None = None         # short cost summary, if system tables readable
    notes: list[str] = field(default_factory=list)   # scan caveats (truncation, skips)
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def ranked_findings(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: (-f.rank, f.category, f.obj))

    def recommended_blueprints(self) -> list[str]:
        seen: list[str] = []
        for f in self.ranked_findings():
            if f.blueprint and f.blueprint not in seen:
                seen.append(f.blueprint)
        return seen
