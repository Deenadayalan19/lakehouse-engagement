"""Render an Assessment as a client-ready markdown report."""
from __future__ import annotations

from .model import Assessment

_SEV_BADGE = {"HIGH": "[HIGH]  ", "MEDIUM": "[MEDIUM]", "LOW": "[LOW]   ", "INFO": "[INFO]  "}


def _human_size(n: int | None) -> str:
    if not n:
        return "-"
    units = ["B", "KB", "MB", "GB", "TB"]
    f = float(n)
    for u in units:
        if f < 1024 or u == units[-1]:
            return f"{f:.0f} {u}" if u == "B" else f"{f:.1f} {u}"
        f /= 1024
    return f"{n} B"


def render_markdown(a: Assessment) -> str:
    ranked = a.ranked_findings()
    counts = {sev: sum(1 for f in ranked if f.severity == sev)
              for sev in ("HIGH", "MEDIUM", "LOW")}
    client_tables = [t for t in a.tables if not t.is_system]
    system_count = len(a.tables) - len(client_tables)

    lines: list[str] = []
    lines.append(f"# Workspace Assessment — `{a.scope}`")
    lines.append("")
    lines.append(f"_Generated {a.generated_at.strftime('%Y-%m-%d %H:%M UTC')} "
                 f"(read-only scan)._")
    lines.append("")

    # Executive summary
    lines.append("## Executive summary")
    lines.append("")
    sys_note = f" (+{system_count} pipeline-internal, excluded)" if system_count else ""
    lines.append(f"- **{len(client_tables)}** client tables scanned across "
                 f"`{a.scope}`{sys_note}.")
    lines.append(f"- **{len(ranked)}** findings: "
                 f"{counts['HIGH']} high, {counts['MEDIUM']} medium, {counts['LOW']} low.")
    if a.cost_note:
        lines.append(f"- Cost signal: {a.cost_note}")
    recs = a.recommended_blueprints()
    if recs:
        lines.append(f"- **Recommended blueprints:** {', '.join(f'`{b}`' for b in recs)}")
    for n in a.notes:
        lines.append(f"- _Note: {n}_")
    lines.append("")

    # Findings, most urgent first
    lines.append("## Findings (most urgent first)")
    lines.append("")
    if not ranked:
        lines.append("No anti-patterns detected. Clean estate.")
    else:
        lines.append("| Sev | Category | Object | Finding | Recommendation | Fix |")
        lines.append("|-----|----------|--------|---------|----------------|-----|")
        for f in ranked:
            bp = f"`{f.blueprint}`" if f.blueprint else "—"
            det = f.detail.replace("|", "\\|")
            rec = f.recommendation.replace("|", "\\|")
            lines.append(f"| {f.severity} | {f.category} | `{f.obj}` | {det} | {rec} | {bp} |")
    lines.append("")

    # Inventory
    lines.append("## Inventory")
    lines.append("")
    lines.append("| Table | Type | Cols | Files | Size | Last modified |")
    lines.append("|-------|------|------|-------|------|---------------|")
    for t in sorted(client_tables, key=lambda x: x.fqn):
        lm = t.last_modified.strftime("%Y-%m-%d") if t.last_modified else "-"
        files = str(t.num_files) if t.num_files is not None else "-"
        lines.append(f"| `{t.fqn}` | {t.table_type} | {len(t.columns)} | "
                     f"{files} | {_human_size(t.size_bytes)} | {lm} |")
    if system_count:
        lines.append("")
        lines.append(f"_{system_count} pipeline-internal object(s) "
                     f"(`__materialization_*`, `event_log_*`) excluded._")
    lines.append("")

    # Next step
    lines.append("## Recommended next step")
    lines.append("")
    if recs:
        lines.append("Define an engagement with these blueprints and run "
                     "`plan` -> `apply --yes` -> `verify` to remediate:")
        lines.append("")
        lines.append("```yaml")
        lines.append("blueprints:")
        for b in recs:
            lines.append(f"  - {b}")
        lines.append("```")
    else:
        lines.append("No remediation blueprints required from this scan.")
    lines.append("")
    return "\n".join(lines)
