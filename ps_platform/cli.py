"""ps_platform CLI — one command per engagement phase.

    python -m ps_platform init      <slug> [--client N] [--blueprints a,b]
    python -m ps_platform discover  --catalog <cat> [--schema <sch>]
    python -m ps_platform plan      <engagement> [--live]
    python -m ps_platform apply     <engagement> [--yes]
    python -m ps_platform destroy   <engagement> [--yes]
    python -m ps_platform verify    <engagement> [--strict]
    python -m ps_platform report    <engagement>
    python -m ps_platform health      <engagement>
    python -m ps_platform genie-space <engagement>
    python -m ps_platform dashboard   <engagement>
    python -m ps_platform insights    <engagement>   (AI-narrated executive insights)
    python -m ps_platform poc         <engagement>   (build -> genie -> dashboard -> insights -> report)
    python -m ps_platform blueprints
    python -m ps_platform profiles
    python -m ps_platform doctor      [<engagement>] [--profile <name>]
    python -m ps_platform ask         "<natural-language question>"

<engagement> is a folder or an engagement.yaml path. Without --yes, apply is a
dry run (prints the plan, mutates nothing). Each engagement targets a workspace
via its `connection.profile` (defined in profiles.yml); with none set it uses
the .env default workspace.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .engagement.model import Engagement
from .engagement.state import EngagementState
from .engagement.plan import build_plan
from .engagement.executor import apply as apply_plan, destroy as destroy_engagement
from .engagement.verify import verify as run_verify, render_evidence
from .engagement.report import render_markdown, write_report
from . import finops


def cmd_init(args) -> None:
    """Scaffold a new engagement folder (deterministic). The author-engagement
    skill then maps the client brief into the config."""
    slug = args.slug
    root = Path("engagements") / slug
    yaml_path = root / "engagement.yaml"
    if yaml_path.exists():
        print(f"Engagement already exists: {yaml_path} (not overwriting).")
        return
    schema = slug.replace("-", "_")
    client = args.client or slug.replace("-", " ").title()
    blueprints = [b.strip() for b in
                  (args.blueprints or "poc_synthetic,uc_governance").split(",") if b.strip()]

    lines = [f"client: {client}", f"slug: {slug}", f"catalog: {args.catalog}",
             f"schema: {schema}", "", "blueprints:"]
    lines += [f"  - {b}" for b in blueprints]
    lines += ["", "config:"]
    if "poc_synthetic" in blueprints:
        lines += ["  poc:", "    rows: 6000", "    days: 30",
                  "    regions: [North, South, East, West]",
                  "    categories: [CategoryA, CategoryB, CategoryC, CategoryD]",
                  "    email_domain: example.com"]
    if "uc_governance" in blueprints:
        create_table = "false" if "poc_synthetic" in blueprints else "true"
        table = "bronze_orders" if "poc_synthetic" in blueprints else "customers"
        lines += ["  governance:", f"    table: {table}",
                  f"    create_table: {create_table}",
                  "    column: email", "    group: analysts"]
    lines += ["  genie:", f"    title: {client} - Genie", "    tables:",
              f"      - {args.catalog}.{schema}.gold_daily_revenue",
              "  dashboard:", f"    title: {client} - Executive POC",
              "    date_col: day", "    measure_col: revenue",
              "    category_col: category", "",
              "requirements:", "  - <requirement from the brief>", "",
              "success_criteria:", "  - id: revenue_view_ready",
              "    description: Gold daily-revenue table is populated",
              "    expectation: at least one day of revenue present",
              f"    check_sql: SELECT count(*) AS days FROM {args.catalog}.{schema}.gold_daily_revenue",
              ""]

    root.mkdir(parents=True, exist_ok=True)
    yaml_path.write_text("\n".join(lines), encoding="utf-8")
    (root / "use-case.md").write_text(
        f"# Use-case brief - {client}\n\n<Paste the client brief here.>\n", encoding="utf-8")
    print(f"Scaffolded {yaml_path}")
    print(f"  blueprints: {', '.join(blueprints)}")
    print("Next: paste the brief into use-case.md, refine the config, then "
          f"`python -m ps_platform poc engagements/{slug}`.")


def _load(path: str) -> Engagement:
    """Load an engagement and activate its target workspace profile."""
    from .drivers.connection import set_active_profile
    p = Path(path)
    if p.is_dir():
        p = p / "engagement.yaml"
    e = Engagement.load(p)
    set_active_profile(e.profile)   # subsequent driver calls target this workspace
    return e


def _print_verify(results) -> None:
    mark = {True: "PASS", False: "FAIL", None: "MANUAL"}
    for r in results:
        print(f"  [{mark[r.passed]:6}] {r.criterion.description}")
        print(f"           {r.detail}")


def cmd_plan(args) -> None:
    e = _load(args.engagement)
    plan = build_plan(e, EngagementState(e.root), live=args.live)
    print(plan.render())
    out = write_report(e, render_markdown(e, plan), "provisioning-plan.md")
    print(f"\nDeliverable: {out}")


def cmd_apply(args) -> None:
    e = _load(args.engagement)
    state = EngagementState(e.root)
    # Reconcile against the live workspace so drift/already-present is handled.
    plan = build_plan(e, state, live=True)
    apply_plan(plan, e, state, dry_run=not args.yes)


def cmd_destroy(args) -> None:
    e = _load(args.engagement)
    state = EngagementState(e.root)
    destroy_engagement(e, state, dry_run=not args.yes)


def cmd_verify(args) -> None:
    e = _load(args.engagement)
    print(f"Verifying success criteria for {e.client}:")
    results = run_verify(e)
    _print_verify(results)
    out = write_report(e, render_evidence(e, results), "verification-evidence.md")
    print(f"\nEvidence: {out}")
    if args.strict and any(r.passed is False for r in results):
        print("STRICT: one or more criteria FAILED.")
        raise SystemExit(1)


def cmd_report(args) -> None:
    from .engagement.report import build_report, render_html
    e = _load(args.engagement)
    state = EngagementState(e.root)
    plan = build_plan(e, state)
    results = run_verify(e)
    cost_note = None
    try:                                    # cost is best-effort (needs system tables)
        cost_note = finops.cost_summary()
    except Exception:  # noqa: BLE001
        pass
    insights = None
    try:
        from .insights.engine import generate_insights
        insights = generate_insights(e)
    except Exception:  # noqa: BLE001
        pass
    report = build_report(e, plan, results, cost_note=cost_note, state=state,
                          insights=insights)
    md = write_report(e, render_markdown(report), "report.md")
    htm = write_report(e, render_html(report), "report.html")
    print(f"Report written: {md}")
    print(f"          HTML: {htm}  (open in a browser, or print to PDF)")


def cmd_health(args) -> None:
    _load(args.engagement)   # activate the engagement's target workspace
    print(finops.cost_summary())


def cmd_discover(args) -> None:
    """Read-only assessment of a client workspace -> ranked findings + report."""
    from .discovery.assess import assess
    from .discovery.report import render_markdown
    from .drivers.connection import set_active_profile

    set_active_profile(args.profile)
    a = assess(args.catalog, args.schema, use_ai=args.ai)
    ranked = a.ranked_findings()
    client_n = sum(1 for t in a.tables if not t.is_system)
    print(f"Assessment of {a.scope}: {client_n} client tables, {len(ranked)} findings.")
    for f in ranked[:12]:
        print(f"  [{f.severity:6}] {f.category:11} {f.obj}")
        print(f"           {f.detail}")
    if len(ranked) > 12:
        print(f"  ... and {len(ranked) - 12} more (see report).")
    recs = a.recommended_blueprints()
    if recs:
        print(f"\nRecommended blueprints: {', '.join(recs)}")

    scope_slug = a.scope.replace(".*", "").replace(".", "-")
    out = Path(args.out) if args.out else \
        Path("assessments") / f"{scope_slug}-assessment.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(a), encoding="utf-8")
    print(f"\nReport written: {out}")


def _provision_genie(e, state) -> str | None:
    """Create/update the engagement's Genie space; returns space_id (or None)."""
    from .drivers.genie import ensure_space
    genie_cfg = e.config.get("genie", {}) or {}
    tables = genie_cfg.get("tables") or [f"{e.catalog}.{e.schema}.gold_daily_revenue"]
    title = genie_cfg.get("title") or f"{e.client} - Genie"
    description = genie_cfg.get("description") or \
        f"Natural-language Q&A for the {e.client} engagement, scoped to its Gold layer."
    existing = (state.get("genie_space") or {}).get("space_id")
    space_id = ensure_space(title, tables, description=description, space_id=existing)
    state.record("genie_space", {"space_id": space_id, "tables": tables, "title": title})
    state.audit(f"genie_space {'updated' if existing else 'created'}: {space_id}")
    return space_id


def _provision_dashboard(e, state) -> "object | None":
    """Create/publish the engagement's KPI dashboard; returns DashboardInfo.
    Adds an AI forecast overlay (actual vs projected) when possible."""
    from .drivers.dashboards import create_kpi_dashboard
    dcfg = e.config.get("dashboard", {}) or {}
    date_col = dcfg.get("date_col", "day")
    measure_col = dcfg.get("measure_col", "revenue")
    table = dcfg.get("table") or f"{e.catalog}.{e.schema}.gold_daily_revenue"
    title = dcfg.get("title") or f"{e.client} - POC"

    # Materialize an actual+forecast table via ai_forecast for the overlay.
    forecast_table = None
    try:
        from .insights.forecast import materialize_forecast
        icfg = e.config.get("insights", {}) or {}
        ft = f"{table}_forecast"
        if materialize_forecast(table, ft, date_col, measure_col,
                                int(icfg.get("forecast_days", 7))):
            forecast_table = ft
            state.record("forecast_table", {"table": ft})
    except Exception:  # noqa: BLE001
        pass

    info = create_kpi_dashboard(
        title, table, date_col=date_col, measure_col=measure_col,
        category_col=dcfg.get("category_col", "category"),
        forecast_table=forecast_table)
    state.record("dashboard", {"dashboard_id": info.dashboard_id,
                               "title": title, "url": info.url,
                               "forecast": bool(forecast_table)})
    state.audit(f"dashboard published: {info.dashboard_id} "
                f"(forecast={'yes' if forecast_table else 'no'})")
    return info


def cmd_genie_space(args) -> None:
    """Provision (or update) the engagement's Genie space over its Gold tables."""
    e = _load(args.engagement)
    state = EngagementState(e.root)
    try:
        space_id = _provision_genie(e, state)
    except Exception as ex:  # noqa: BLE001
        if "does not exist" in str(ex):
            print("Cannot create the Genie space yet - its tables don't exist.")
            print("  Run `apply --yes` first to build the Gold layer, then re-run.")
            return
        raise
    print(f"Genie space ready: {space_id}")
    print(f"\nAdd to .env to use `ask`:  GENIE_SPACE_ID={space_id}")


def cmd_dashboard(args) -> None:
    """Create + publish an AI/BI dashboard over the engagement's Gold layer."""
    e = _load(args.engagement)
    state = EngagementState(e.root)
    info = _provision_dashboard(e, state)
    print(f"Dashboard published: {info.display_name}")
    print(f"  {info.url}")


def cmd_visual(args) -> None:
    """Render a self-contained HTML executive dashboard from the Gold data."""
    from .engagement.visual_dashboard import build_html
    e = _load(args.engagement)
    out = write_report(e, build_html(e), "dashboard.html")
    print(f"HTML dashboard written: {out}")
    print("  Open in any browser (no Databricks login needed).")


def cmd_lineage(args) -> None:
    """Render Unity Catalog table lineage for the engagement's schema."""
    from . import lineage
    e = _load(args.engagement)
    edges = lineage.table_lineage(e.catalog, e.schema)
    print(f"Lineage for {e.catalog}.{e.schema}: {len(edges)} edge(s)")
    for src, tgt in edges[:20]:
        print(f"  {src}  ->  {tgt}")
    out = write_report(e, lineage.render_markdown(e.catalog, e.schema, edges), "lineage.md")
    print(f"\nWritten: {out}  (Mermaid graph renders on GitHub)")


def cmd_insights(args) -> None:
    """AI Insight Engine: profile the Gold data and have Databricks' LLM narrate it."""
    from .insights.engine import generate_insights
    e = _load(args.engagement)
    ins = generate_insights(e)
    print(f"AI insights for {e.client} (via {ins.source}):\n")
    print(ins.narrative_md)
    body = (f"# AI Executive Insights — {e.client}\n\n{ins.narrative_md}\n\n"
            f"_Generated in-warehouse by Databricks {ins.source}._\n")
    out = write_report(e, body, "ai-insights.md")
    print(f"\nWritten: {out}")


def cmd_poc(args) -> None:
    """One-shot POC: build resources -> Genie space -> dashboard -> deliverable."""
    from .engagement.report import build_report, render_html
    e = _load(args.engagement)
    state = EngagementState(e.root)

    print(f"=== POC build for {e.client} ===")
    print("\n[1/4] Provisioning resources ...")
    plan = build_plan(e, state, live=True)
    apply_plan(plan, e, state, dry_run=False)

    print("\n[2/4] Provisioning Genie space ...")
    try:
        space_id = _provision_genie(e, state)
        print(f"      Genie space: {space_id}")
    except Exception as ex:  # noqa: BLE001
        print(f"      skipped: {str(ex)[:120]}")

    print("\n[3/4] Building dashboards ...")
    try:
        info = _provision_dashboard(e, state)
        print(f"      Databricks AI/BI dashboard: {info.url}")
    except Exception as ex:  # noqa: BLE001
        print(f"      skipped: {str(ex)[:160]}")
    try:
        from .engagement.visual_dashboard import build_html
        out = write_report(e, build_html(e), "dashboard.html")
        print(f"      Offline HTML dashboard: {out}")
    except Exception as ex:  # noqa: BLE001
        print(f"      HTML dashboard skipped: {str(ex)[:120]}")

    print("\n[4/5] Generating AI executive insights ...")
    insights = None
    try:
        from .insights.engine import generate_insights
        insights = generate_insights(e)
        print(f"      insights via {insights.source}")
    except Exception as ex:  # noqa: BLE001
        print(f"      skipped: {str(ex)[:120]}")

    print("\n[5/5] Verifying + generating deliverable ...")
    results = run_verify(e)
    _print_verify(results)
    report = build_report(e, plan, results, state=state, insights=insights)
    md = write_report(e, render_markdown(report), "report.md")
    write_report(e, render_html(report), "report.html")
    write_report(e, render_evidence(e, results), "verification-evidence.md")
    print(f"\nPOC complete. Deliverable: {md}")


def cmd_ask(args) -> None:
    from .drivers.genie import ask
    print(ask(" ".join(args.question)))


def cmd_blueprints(args) -> None:
    from .blueprints.base import _REGISTRY
    import ps_platform.blueprints  # noqa: F401  (ensures registration)
    for name in sorted(_REGISTRY):
        print(name)


def cmd_profiles(args) -> None:
    """List configured client-workspace connection profiles."""
    from .drivers.profiles import list_profiles, PROFILES_PATH
    names = list_profiles()
    print("Connection profiles:")
    print("  default            (.env DATABRICKS_HOST/DATABRICKS_TOKEN)")
    for n in names:
        print(f"  {n}")
    if not names:
        print(f"\n  No named profiles. Create {PROFILES_PATH.name} to add client "
              f"workspaces (see profiles.example.yml).")


def cmd_doctor(args) -> None:
    """Verify connectivity to a target workspace (engagement or --profile)."""
    from .drivers.connection import (get_client, set_active_profile,
                                     workspace_host, active_profile)
    if args.engagement:
        e = _load(args.engagement)          # activates e.profile
        label = f"{e.client} (profile: {e.profile or 'default'})"
    else:
        set_active_profile(args.profile)
        label = f"profile: {args.profile or 'default'}"
    try:
        who = get_client().current_user.me().user_name
        print(f"OK  {label}")
        print(f"    host: {workspace_host()}")
        print(f"    authenticated as: {who}")
    except Exception as ex:  # noqa: BLE001
        print(f"FAIL {label}")
        print(f"    {str(ex)[:300]}")
        raise SystemExit(1)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ps_platform",
                                description="Databricks Professional-Services engagement engine")
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, fn, needs_engagement=True):
        sp = sub.add_parser(name)
        if needs_engagement:
            sp.add_argument("engagement", help="engagement folder or engagement.yaml")
        sp.set_defaults(func=fn)
        return sp

    ini = sub.add_parser("init", help="scaffold a new engagement folder")
    ini.add_argument("slug", help="engagement slug (folder name)")
    ini.add_argument("--client", help="client display name (default: derived from slug)")
    ini.add_argument("--catalog", default="main", help="target catalog (default: main)")
    ini.add_argument("--blueprints", help="comma-separated blueprints "
                     "(default: poc_synthetic,uc_governance)")
    ini.set_defaults(func=cmd_init)

    disc = sub.add_parser("discover", help="read-only assessment of a client workspace")
    disc.add_argument("--catalog", required=True, help="catalog to assess")
    disc.add_argument("--schema", help="restrict to one schema (default: all schemas)")
    disc.add_argument("--out", help="report output path (default: assessments/<scope>-assessment.md)")
    disc.add_argument("--profile", help="connection profile / target workspace (default: .env)")
    disc.add_argument("--ai", action="store_true",
                      help="use semantic ai_classify for PII detection (AI-powered)")
    disc.set_defaults(func=cmd_discover)

    pl = add("plan", cmd_plan)
    pl.add_argument("--live", action="store_true",
                    help="probe the workspace for drift (default: offline plan)")
    ap = add("apply", cmd_apply)
    ap.add_argument("--yes", action="store_true", help="actually apply (else dry run)")
    dstr = add("destroy", cmd_destroy)
    dstr.add_argument("--yes", action="store_true", help="actually tear down (else dry run)")
    vf = add("verify", cmd_verify)
    vf.add_argument("--strict", action="store_true",
                    help="exit non-zero if any criterion fails (gates handover)")
    add("report", cmd_report)
    add("health", cmd_health)
    add("genie-space", cmd_genie_space)
    add("dashboard", cmd_dashboard)
    add("visual", cmd_visual)
    add("insights", cmd_insights)
    add("lineage", cmd_lineage)
    add("poc", cmd_poc)
    add("blueprints", cmd_blueprints, needs_engagement=False)
    add("profiles", cmd_profiles, needs_engagement=False)

    doc = sub.add_parser("doctor", help="verify connectivity to a target workspace")
    doc.add_argument("engagement", nargs="?", help="engagement folder (uses its profile)")
    doc.add_argument("--profile", help="verify a named profile instead of an engagement")
    doc.set_defaults(func=cmd_doctor)

    ask_p = sub.add_parser("ask", help="ask Genie a natural-language data question")
    ask_p.add_argument("question", nargs="+", help="the question, in plain English")
    ask_p.set_defaults(func=cmd_ask)
    return p


def main(argv=None) -> None:
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
