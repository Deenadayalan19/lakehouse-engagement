"""Anti-pattern detectors. Each turns inventory into ranked, actionable findings.

A detector is a pure function of the inventory (plus, where noted, one extra
read-only query). Every finding points at the blueprint that would remediate it,
so an assessment reads as "here's what's wrong -> here's the fix we'd apply".
"""
from __future__ import annotations

from datetime import datetime, timezone

from ..drivers.sql import run_sql
from .model import Finding, TableInfo

# Column-name fragments that strongly imply PII. Deliberately conservative to
# keep false positives low; matched case-insensitively as substrings.
PII_HINTS = (
    "email", "e_mail", "ssn", "social_security", "phone", "mobile",
    "dob", "date_of_birth", "birth", "credit_card", "card_number", "cardno",
    "passport", "tax_id", "national_id", "salary", "income",
)

SMALL_FILE_MB = 32          # avg file smaller than this = small-file problem
SMALL_FILE_MIN_FILES = 8    # ...but only once there are enough files to matter
BIG_TABLE_BYTES = 1 * 1024 ** 3   # 1 GB: below this, layout tuning rarely pays off
STALE_DAYS = 90


def _masked_columns(catalog: str) -> tuple[set[tuple[str, str, str]], bool]:
    """Return ({(schema, table, column) with a mask}, available?).

    Uses information_schema.column_masks when the workspace exposes it; if not,
    availability is False and PII findings downgrade to "verify" rather than assert.
    """
    try:
        res = run_sql(
            f"SELECT table_schema, table_name, column_name "
            f"FROM {catalog}.information_schema.column_masks"
        )
        return {(r[0], r[1], r[2]) for r in res.rows}, True
    except Exception:  # noqa: BLE001
        return set(), False


def detect_unmasked_pii(tables: list[TableInfo], catalog: str) -> list[Finding]:
    masked, mask_info_available = _masked_columns(catalog)
    findings: list[Finding] = []
    for t in tables:
        for c in t.columns:
            lname = c.name.lower()
            if not any(h in lname for h in PII_HINTS):
                continue
            if (t.schema, t.name, c.name) in masked:
                continue
            if mask_info_available:
                sev, detail = "HIGH", (
                    f"Column '{c.name}' looks like PII and has no column mask.")
            else:
                sev, detail = "MEDIUM", (
                    f"Column '{c.name}' looks like PII; masking could not be "
                    f"confirmed on this workspace — verify a mask is applied.")
            findings.append(Finding(
                severity=sev, category="governance", obj=f"{t.fqn}.{c.name}",
                detail=detail,
                recommendation="Apply a column mask restricting the raw value to "
                               "authorized groups (see the uc_governance blueprint).",
                blueprint="uc_governance",
            ))
    return findings


# Categories for semantic PII classification via Databricks ai_classify.
PII_CATEGORIES = ["email address", "person name", "phone number", "postal address",
                  "government id", "financial account number", "not personal data"]
_NON_PII = "not personal data"
MAX_AI_COLS = 12   # bound ai_classify calls per table


def _string_columns(t: TableInfo) -> list[str]:
    return [c.name for c in t.columns
            if c.data_type and c.data_type.lower().startswith(("string", "varchar", "char"))]


def semantic_pii(table: str, columns: list[str]) -> dict[str, str]:
    """Classify each string column's *sample values* into a PII category via
    ai_classify — catches PII regardless of how the column is named. Returns
    {column: category}. Best-effort; empty on any failure."""
    cols = columns[:MAX_AI_COLS]
    if not cols:
        return {}
    cats = "array(" + ", ".join(f"'{c}'" for c in PII_CATEGORIES) + ")"
    selects = ", ".join(
        f"ai_classify(concat_ws(' | ', slice(collect_set(CAST(`{c}` AS STRING)), 1, 3)), "
        f"{cats}) AS `{c}`" for c in cols)
    sql = f"SELECT {selects} FROM (SELECT * FROM {table} LIMIT 200)"
    try:
        res = run_sql(sql)
        if not res.rows:
            return {}
        return {col: str(val) for col, val in zip(res.columns, res.rows[0])}
    except Exception:  # noqa: BLE001
        return {}


def detect_semantic_pii(tables: list[TableInfo], catalog: str) -> list[Finding]:
    """AI-powered PII findings: classify column contents and flag PII that name
    matching would miss. Higher-confidence, typed findings."""
    masked, _ = _masked_columns(catalog)
    findings: list[Finding] = []
    for t in tables:
        classes = semantic_pii(t.fqn, _string_columns(t))
        for col, label in classes.items():
            if not label or label == _NON_PII:
                continue
            is_masked = (t.schema, t.name, col) in masked
            sev = "LOW" if is_masked else "HIGH"
            state = "masked" if is_masked else "UNMASKED"
            findings.append(Finding(
                severity=sev, category="governance", obj=f"{t.fqn}.{col}",
                detail=f"ai_classify identified column contents as '{label}' PII "
                       f"({state}).",
                recommendation=("Already masked — confirm the policy is correct."
                                if is_masked else
                                "Apply a column mask (uc_governance blueprint)."),
                blueprint=None if is_masked else "uc_governance"))
    return findings


def detect_small_files(tables: list[TableInfo]) -> list[Finding]:
    findings: list[Finding] = []
    for t in tables:
        avg = t.avg_file_mb
        if avg is None or (t.num_files or 0) < SMALL_FILE_MIN_FILES:
            continue
        if avg < SMALL_FILE_MB:
            findings.append(Finding(
                severity="MEDIUM", category="performance", obj=t.fqn,
                detail=f"{t.num_files} files averaging {avg:.1f} MB "
                       f"(small-file problem hurts scan performance).",
                recommendation="Run OPTIMIZE (and consider auto-compaction / "
                               "liquid clustering) to coalesce small files.",
                blueprint="perf_lab",
            ))
    return findings


def detect_unoptimized_layout(tables: list[TableInfo]) -> list[Finding]:
    findings: list[Finding] = []
    for t in tables:
        if (t.size_bytes or 0) < BIG_TABLE_BYTES:
            continue
        if not t.partition_columns and not t.clustering_columns:
            gb = t.size_bytes / 1024 ** 3
            findings.append(Finding(
                severity="MEDIUM", category="performance", obj=t.fqn,
                detail=f"{gb:.1f} GB table with no partitioning or clustering — "
                       f"queries likely full-scan.",
                recommendation="Add liquid clustering on common predicate columns.",
                blueprint="perf_lab",
            ))
    return findings


def detect_stale_tables(tables: list[TableInfo], days: int = STALE_DAYS) -> list[Finding]:
    now = datetime.now(timezone.utc)
    findings: list[Finding] = []
    for t in tables:
        if not t.last_modified:
            continue
        age = (now - t.last_modified).days
        if age >= days:
            findings.append(Finding(
                severity="LOW", category="hygiene", obj=t.fqn,
                detail=f"Not modified in {age} days — possibly abandoned.",
                recommendation="Confirm ownership; archive or drop if unused.",
                blueprint=None,
            ))
    return findings


def detect_missing_comments(tables: list[TableInfo]) -> list[Finding]:
    findings: list[Finding] = []
    for t in tables:
        if not (t.comment or "").strip():
            findings.append(Finding(
                severity="LOW", category="hygiene", obj=t.fqn,
                detail="No table comment — undocumented asset.",
                recommendation="Add a COMMENT describing purpose and ownership.",
                blueprint=None,
            ))
    return findings


def detect_cost_antipatterns(catalog: str) -> tuple[list[Finding], str | None]:
    """Best-effort cost read from system.billing.usage. Returns (findings, note)."""
    try:
        res = run_sql(
            "SELECT sku_name, round(sum(usage_quantity), 1) AS dbu "
            "FROM system.billing.usage "
            "WHERE usage_date >= current_date() - INTERVAL 30 DAYS "
            "GROUP BY sku_name ORDER BY dbu DESC LIMIT 5"
        )
    except Exception:  # noqa: BLE001
        return [], None

    if not res.rows:
        return [], "No billing usage in the last 30 days."

    note = "Top DBU by SKU (30d): " + "; ".join(
        f"{r[0]}={r[1]}" for r in res.rows)
    findings: list[Finding] = []
    for sku, dbu in res.rows:
        upper = str(sku).upper()
        # Classic (non-serverless) all-purpose compute is the waste signal:
        # serverless auto-terminates, so it isn't the "idle cluster" anti-pattern.
        if "ALL_PURPOSE" in upper and "SERVERLESS" not in upper:
            findings.append(Finding(
                severity="MEDIUM", category="cost", obj=str(sku),
                detail=f"Classic all-purpose compute is a top spender ({dbu} DBU/30d); "
                       f"scheduled work on always-on all-purpose clusters is wasteful.",
                recommendation="Move scheduled/ETL work to jobs compute or "
                               "serverless; reserve all-purpose for interactive use.",
                blueprint=None,
            ))
    return findings, note


def run_all(tables: list[TableInfo], catalog: str,
            use_ai: bool = False) -> tuple[list[Finding], str | None]:
    """Run every detector; return (all findings, cost note).

    System/pipeline-managed objects are excluded from asset-level detectors —
    a consultant cares about client tables, not a pipeline's internal event log.
    With ``use_ai`` the PII scan is upgraded to semantic classification
    (ai_classify), which supersedes name-based PII findings for the same column.
    """
    tables = [t for t in tables if not t.is_system]
    findings: list[Finding] = []
    if use_ai:
        ai_pii = detect_semantic_pii(tables, catalog)
        findings += ai_pii
        flagged = {f.obj for f in ai_pii}
        # keep name-based PII only for columns the AI scan didn't already cover
        findings += [f for f in detect_unmasked_pii(tables, catalog)
                     if f.obj not in flagged]
    else:
        findings += detect_unmasked_pii(tables, catalog)
    findings += detect_small_files(tables)
    findings += detect_unoptimized_layout(tables)
    findings += detect_stale_tables(tables)
    findings += detect_missing_comments(tables)
    cost_findings, cost_note = detect_cost_antipatterns(catalog)
    findings += cost_findings
    return findings, cost_note
