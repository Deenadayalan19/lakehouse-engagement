"""Client-ready engagement deliverables.

Builds one structured report (exec summary, traceability, what-we-built,
verification evidence, cost impact, operations runbook) and renders it to both
Markdown and a styled, self-contained HTML file that prints straight to PDF —
the artifact a consultant actually hands to a client. Content is assembled once
as typed blocks so the two formats never drift apart.
"""
from __future__ import annotations

import html
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .model import Engagement
from .plan import Plan
from .verify import CriterionResult

# --------------------------------------------------------------------------- #
# Typed content blocks — rendered by both the markdown and HTML backends.
# --------------------------------------------------------------------------- #
Block = tuple  # ("p", str) | ("ul", list[str]) | ("table", (headers, rows)) | ("code", str)


@dataclass
class Section:
    title: str
    blocks: list[Block] = field(default_factory=list)


@dataclass
class Report:
    engagement: Engagement
    sections: list[Section] = field(default_factory=list)


_MARK = {True: "PASS", False: "FAIL", None: "MANUAL"}


# --------------------------------------------------------------------------- #
# Section builders
# --------------------------------------------------------------------------- #
def _exec_summary(e: Engagement, plan: Plan,
                  verification: list[CriterionResult] | None) -> Section:
    changes = len(plan.mutating)
    blocks: list[Block] = []
    if verification:
        npass = sum(1 for v in verification if v.passed is True)
        nfail = sum(1 for v in verification if v.passed is False)
        nman = sum(1 for v in verification if v.passed is None)
        status = ("all success criteria met" if nfail == 0 and npass
                  else f"{nfail} criteria not yet met")
        blocks.append(("p",
            f"We delivered the **{e.client}** engagement across "
            f"{len(e.blueprints)} accelerator(s), provisioning {changes} "
            f"resource(s) in Unity Catalog. Verification: **{npass} passed, "
            f"{nfail} failed, {nman} manual** — {status}."))
    else:
        blocks.append(("p",
            f"This report describes the planned **{e.client}** engagement: "
            f"{len(e.blueprints)} accelerator(s) provisioning {changes} "
            f"resource(s) in `{e.catalog}.{e.schema}` on Unity Catalog."))
    blocks.append(("ul", [
        f"Target: `{e.catalog}.{e.schema}`"
        + (f" · workspace profile `{e.profile}`" if e.profile else ""),
        f"Accelerators: " + ", ".join(f"`{b}`" for b in e.blueprints),
    ]))
    return Section("Executive summary", blocks)


def _requirements(e: Engagement, verification: list[CriterionResult] | None) -> Section:
    blocks: list[Block] = []
    if e.requirements:
        blocks.append(("p", "The client's stated requirements for this engagement:"))
        blocks.append(("ul", list(e.requirements)))
    # Traceability: the measurable criteria that prove the outcomes.
    if verification is not None:
        rows = [[v.criterion.description, v.criterion.expectation,
                 _MARK[v.passed], v.detail] for v in verification]
        blocks.append(("table", (["Success criterion", "Expectation",
                                   "Result", "Evidence"], rows)))
    return Section("Requirements & traceability", blocks)


def _what_we_built(plan: Plan) -> Section:
    rows = [[a.change.value + (" (drift)" if a.drift else ""),
             a.resource.kind, a.resource.id, a.resource.reason]
            for a in plan.actions]
    return Section("What we built", [
        ("p", f"{len(plan.mutating)} change(s); each resource is tied to the "
              f"requirement it serves (traceability)."),
        ("table", (["Change", "Kind", "Resource", "Why"], rows)),
    ])


def _evidence(verification: list[CriterionResult]) -> Section:
    blocks: list[Block] = []
    for v in verification:
        blocks.append(("p", f"**[{_MARK[v.passed]}] {v.criterion.id}** — "
                            f"{v.criterion.description} · {v.detail}"))
        if v.evidence_columns:
            blocks.append(("table", (v.evidence_columns,
                                     [list(r) for r in v.evidence_rows])))
    blocks.append(("p", "_Full SQL + results are captured in "
                        "`verification-evidence.md`._"))
    return Section("Verification evidence", blocks)


def _cost(cost_note: str | None) -> Section | None:
    if not cost_note:
        return None
    return Section("Cost impact", [("code", cost_note)])


def _runbook(e: Engagement, state) -> Section:
    """Operational handover — how a small team runs this after we leave."""
    items: list[str] = []
    if "lakehouse_medallion" in e.blueprints:
        items.append(f"Refresh the medallion: the serverless DLT pipeline "
                     f"`ps_{e.slug}_medallion` rebuilds Bronze -> Silver -> Gold. "
                     f"Run it from Workflows, or re-run `apply`.")
    if "uc_governance" in e.blueprints:
        items.append("PII stays masked by Unity Catalog at query time — no app "
                     "code required. Re-check with `verify`.")
    genie = (state.get("genie_space") if state else None) or {}
    if genie.get("space_id"):
        items.append(f"Ask questions in natural language via Genie space "
                     f"`{genie['space_id']}` (CLI: `ask \"...\"`).")
    items += [
        "Detect drift anytime with `plan --live`; `apply --yes` re-converges "
        "(idempotent, safe to re-run).",
        "Every change is recorded in `state.json` + `audit.log` for traceability.",
        "Tear the environment down with `destroy --yes` when the POC ends.",
    ]
    return Section("Operations runbook", [("ul", items)])


def _ai_insights(insights) -> Section:
    return Section("AI-generated executive insights", [
        ("md", insights.narrative_md),
        ("p", f"_Generated in-warehouse by Databricks `{insights.source}` — "
              f"grounded in the engagement's own Gold data._"),
    ])


def build_report(
    engagement: Engagement,
    plan: Plan,
    verification: list[CriterionResult] | None = None,
    cost_note: str | None = None,
    state=None,
    insights=None,
) -> Report:
    secs = [_exec_summary(engagement, plan, verification)]
    if insights is not None:
        secs.append(_ai_insights(insights))
    secs += [_requirements(engagement, verification), _what_we_built(plan)]
    if verification:
        secs.append(_evidence(verification))
    cost = _cost(cost_note)
    if cost:
        secs.append(cost)
    secs.append(_runbook(engagement, state))
    return Report(engagement, secs)


# --------------------------------------------------------------------------- #
# Renderers
# --------------------------------------------------------------------------- #
def _md_block(b: Block) -> list[str]:
    kind = b[0]
    if kind == "md":            # already Markdown (e.g. an AI narrative)
        return [b[1], ""]
    if kind == "p":
        return [b[1], ""]
    if kind == "ul":
        return [*(f"- {i}" for i in b[1]), ""]
    if kind == "code":
        return ["```", b[1], "```", ""]
    if kind == "table":
        headers, rows = b[1]
        out = ["| " + " | ".join(headers) + " |",
               "|" + "|".join("---" for _ in headers) + "|"]
        for r in rows:
            out.append("| " + " | ".join(
                "" if c is None else str(c).replace("|", "\\|") for c in r) + " |")
        out.append("")
        return out
    return []


def render_markdown(report_or_engagement, plan=None, verification=None,
                    cost_note=None, state=None, insights=None) -> str:
    """Render Markdown. Accepts a prebuilt Report, or (engagement, plan, ...)."""
    report = (report_or_engagement if isinstance(report_or_engagement, Report)
              else build_report(report_or_engagement, plan, verification,
                                cost_note, state, insights))
    e = report.engagement
    lines = [f"# Engagement Report — {e.client}",
             f"_Generated {date.today().isoformat()} · engagement `{e.slug}`_", ""]
    for s in report.sections:
        lines.append(f"## {s.title}")
        lines.append("")
        for b in s.blocks:
            lines += _md_block(b)
    return "\n".join(lines).rstrip() + "\n"


_HTML_CSS = """
:root{--ink:#1a2233;--muted:#5b6b82;--line:#e2e8f0;--accent:#2f6df6;--pass:#0a7d33;--fail:#c0392b;}
*{box-sizing:border-box}body{font:15px/1.55 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
color:var(--ink);max-width:860px;margin:40px auto;padding:0 24px;background:#fff}
h1{font-size:28px;margin:0 0 4px;border-bottom:3px solid var(--accent);padding-bottom:10px}
.meta{color:var(--muted);margin:0 0 28px}
h2{font-size:19px;margin:32px 0 10px;color:var(--accent)}
ul{margin:8px 0 8px 20px;padding:0}li{margin:4px 0}
table{border-collapse:collapse;width:100%;margin:10px 0;font-size:13.5px}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:#f5f8ff;font-weight:600}
tr:nth-child(even) td{background:#fafbfc}
code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
pre{background:#0f172a;color:#e2e8f0;padding:14px;border-radius:8px;overflow:auto;font-size:12.5px}
:not(pre)>code{background:#eef2f7;padding:1px 5px;border-radius:4px;font-size:12.5px}
.badge{font-weight:700}.PASS{color:var(--pass)}.FAIL{color:var(--fail)}
.insight{background:#f5f8ff;border-left:4px solid var(--accent);border-radius:6px;
padding:4px 18px;margin:8px 0}.insight h3{margin:14px 0 6px;color:var(--ink);font-size:16px}
.insight h4{margin:12px 0 4px;color:var(--muted);font-size:14px}
@media print{body{margin:0}h2{page-break-after:avoid}}
"""


def _html_inline(text: str) -> str:
    """Minimal inline markdown -> HTML: **bold** and `code`, everything escaped."""
    import re
    out, i = [], 0
    for m in re.finditer(r"\*\*(.+?)\*\*|`(.+?)`", text):
        out.append(html.escape(text[i:m.start()]))
        if m.group(1) is not None:
            out.append(f"<strong>{html.escape(m.group(1))}</strong>")
        else:
            out.append(f"<code>{html.escape(m.group(2))}</code>")
        i = m.end()
    out.append(html.escape(text[i:]))
    return "".join(out)


def _html_cell(text) -> str:
    s = "" if text is None else str(text)
    if s in ("PASS", "FAIL"):
        return f'<span class="badge {s}">{s}</span>'
    return _html_inline(s)


def _md_to_html(text: str) -> str:
    """Light Markdown -> HTML for AI narratives: headings, bullets, bold, paras."""
    out: list[str] = []
    in_list = False
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            if in_list:
                out.append("</ul>"); in_list = False
            continue
        if line.startswith(("* ", "- ")):
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append(f"<li>{_html_inline(line[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>"); in_list = False
        if line.startswith("### "):
            out.append(f"<h4>{_html_inline(line[4:])}</h4>")
        elif line.startswith("## "):
            out.append(f"<h3>{_html_inline(line[3:])}</h3>")
        elif line.startswith("# "):
            out.append(f"<h3>{_html_inline(line[2:])}</h3>")
        else:
            out.append(f"<p>{_html_inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    return "".join(out)


def _html_block(b: Block) -> str:
    kind = b[0]
    if kind == "md":
        return f'<div class="insight">{_md_to_html(b[1])}</div>'
    if kind == "p":
        return f"<p>{_html_inline(b[1])}</p>"
    if kind == "ul":
        return "<ul>" + "".join(f"<li>{_html_inline(i)}</li>" for i in b[1]) + "</ul>"
    if kind == "code":
        return f"<pre>{html.escape(b[1])}</pre>"
    if kind == "table":
        headers, rows = b[1]
        head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{_html_cell(c)}</td>" for c in r)
                       + "</tr>" for r in rows)
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
    return ""


def render_html(report_or_engagement, plan=None, verification=None,
                cost_note=None, state=None, insights=None) -> str:
    report = (report_or_engagement if isinstance(report_or_engagement, Report)
              else build_report(report_or_engagement, plan, verification,
                                cost_note, state, insights))
    e = report.engagement
    body = [f"<h1>Engagement Report — {html.escape(e.client)}</h1>",
            f'<p class="meta">Generated {date.today().isoformat()} · '
            f"engagement <code>{html.escape(e.slug)}</code></p>"]
    for s in report.sections:
        body.append(f"<h2>{html.escape(s.title)}</h2>")
        body += [_html_block(b) for b in s.blocks]
    return (f"<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>Engagement Report — {html.escape(e.client)}</title>"
            f"<style>{_HTML_CSS}</style></head><body>{''.join(body)}</body></html>")


def write_report(engagement: Engagement, content: str, name: str = "report.md") -> Path:
    out_dir = (engagement.root or Path(".")) / "deliverables"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / name
    out.write_text(content, encoding="utf-8")
    return out
