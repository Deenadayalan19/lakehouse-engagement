"""Verify: turn SOW success criteria into executable, evidence-capturing checks.

A criterion doesn't just print PASS — it runs its SQL, evaluates the *result*
against the expectation, and keeps the returned rows as evidence for handover.
``verify --strict`` (see CLI) fails the process if any criterion fails, so it can
gate a client sign-off in CI.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .model import Engagement, SuccessCriterion
from ..blueprints.base import get_blueprint


@dataclass
class CriterionResult:
    criterion: SuccessCriterion
    passed: bool | None      # None = manual / not auto-checkable
    detail: str
    evidence_columns: list[str] = field(default_factory=list)
    evidence_rows: list[list] = field(default_factory=list)


def all_criteria(engagement: Engagement) -> list[SuccessCriterion]:
    """SOW criteria (engagement.yaml) plus criteria promised by each blueprint."""
    criteria = list(engagement.success_criteria)
    seen = {c.id for c in criteria}
    for bp_name in engagement.blueprints:
        for c in get_blueprint(bp_name).success_criteria(engagement):
            if c.id not in seen:
                criteria.append(c)
                seen.add(c.id)
    return criteria


def _evaluate(rows: list[list]) -> tuple[bool, str]:
    """Decide pass/fail from a result set.

    Heuristic tuned to how criteria are written: a leading numeric/boolean cell
    is the metric (count>0 or truthy = pass); otherwise any returned row passes.
    An empty result always fails — "the thing we asked for isn't there".
    """
    if not rows:
        return False, "no rows returned (expected evidence)"
    first = rows[0][0] if rows[0] else None
    # numeric metric (e.g. count(*))
    try:
        n = float(first)
        return (n > 0, f"metric={first} (pass if > 0)")
    except (TypeError, ValueError):
        pass
    if isinstance(first, bool):
        return first, f"boolean={first}"
    if isinstance(first, str) and first.lower() in ("true", "false"):
        return first.lower() == "true", f"boolean={first}"
    return True, f"{len(rows)} row(s) returned"


def verify(engagement: Engagement) -> list[CriterionResult]:
    """Run each criterion's SQL check (read-only), evaluating and capturing evidence.
    Criteria without SQL are returned as manual (passed=None) to attest."""
    results: list[CriterionResult] = []
    for c in all_criteria(engagement):
        if not c.check_sql:
            results.append(CriterionResult(c, None, "manual attestation required"))
            continue
        try:
            from ..drivers.sql import run_sql
            res = run_sql(c.check_sql)
            passed, detail = _evaluate(res.rows)
            results.append(CriterionResult(
                c, passed, detail,
                evidence_columns=res.columns, evidence_rows=res.rows[:10]))
        except Exception as e:  # noqa: BLE001 — surface the failure to the report
            results.append(CriterionResult(c, False, f"check errored: {e}"))
    return results


def render_evidence(engagement: Engagement, results: list[CriterionResult]) -> str:
    """Render a handover evidence artifact: each criterion's SQL + returned rows."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    mark = {True: "PASS", False: "FAIL", None: "MANUAL"}
    lines = [f"# Verification Evidence — {engagement.client}", "",
             f"_Generated {ts}._", ""]
    n_pass = sum(1 for r in results if r.passed is True)
    n_fail = sum(1 for r in results if r.passed is False)
    n_manual = sum(1 for r in results if r.passed is None)
    lines.append(f"**{n_pass} passed, {n_fail} failed, {n_manual} manual** "
                 f"of {len(results)} criteria.")
    lines.append("")
    for r in results:
        c = r.criterion
        lines.append(f"## [{mark[r.passed]}] {c.id} — {c.description}")
        lines.append(f"- Expectation: {c.expectation}")
        lines.append(f"- Result: {r.detail}")
        if c.check_sql:
            lines.append("")
            lines.append("```sql")
            lines.append(c.check_sql)
            lines.append("```")
        if r.evidence_columns:
            lines.append("")
            lines.append("| " + " | ".join(r.evidence_columns) + " |")
            lines.append("|" + "|".join("---" for _ in r.evidence_columns) + "|")
            for row in r.evidence_rows:
                lines.append("| " + " | ".join(
                    "" if v is None else str(v) for v in row) + " |")
        lines.append("")
    return "\n".join(lines)
