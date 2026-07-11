"""Self-contained HTML executive dashboard rendered from the Gold data.

A dependency-free, offline-openable companion to the Databricks Lakeview
dashboard: KPI cards, an actual-vs-forecast revenue trend, and revenue by
category — drawn as inline SVG from live query results, so it always shows real
data and can be verified/screenshotted without a Databricks login.
"""
from __future__ import annotations

import html
from datetime import date

from ..drivers.sql import run_sql
from ..engagement.model import Engagement


def _rows(sql: str):
    try:
        return run_sql(sql).rows
    except Exception:  # noqa: BLE001
        return []


def _fmt(n: float) -> str:
    return f"{n:,.0f}"


def _line_chart(actual: list[tuple[str, float]], forecast: list[tuple[str, float]],
                w: int = 760, h: int = 280) -> str:
    ml, mr, mt, mb = 64, 16, 16, 34
    pw, ph = w - ml - mr, h - mt - mb
    pts = actual + forecast
    if not pts:
        return "<p>No data.</p>"
    ys = [v for _, v in pts]
    ymax = max(ys) * 1.12 or 1
    n = len(pts)

    def X(i: int) -> float:
        return ml + (i * pw / (n - 1) if n > 1 else pw / 2)

    def Y(v: float) -> float:
        return mt + ph - (v / ymax) * ph

    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg">']
    # y gridlines + labels
    for k in range(5):
        gy = mt + ph - k * ph / 4
        val = ymax * k / 4
        out.append(f'<line x1="{ml}" y1="{gy:.0f}" x2="{w-mr}" y2="{gy:.0f}" '
                   f'stroke="#e2e8f0"/>')
        out.append(f'<text x="{ml-8}" y="{gy+4:.0f}" text-anchor="end" '
                   f'font-size="11" fill="#5b6b82">{_fmt(val)}</text>')
    # x labels (first, middle, last)
    for i in (0, n // 2, n - 1):
        out.append(f'<text x="{X(i):.0f}" y="{h-12}" text-anchor="middle" '
                   f'font-size="11" fill="#5b6b82">{html.escape(pts[i][0])}</text>')
    # actual polyline
    aline = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(actual))
    out.append(f'<polyline points="{aline}" fill="none" stroke="#2f6df6" '
               f'stroke-width="2.5"/>')
    # forecast polyline (starts at last actual point, dashed)
    if forecast:
        start = len(actual) - 1
        fline = [f"{X(start):.1f},{Y(actual[-1][1]):.1f}"]
        fline += [f"{X(start+1+i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(forecast)]
        out.append(f'<polyline points="{" ".join(fline)}" fill="none" '
                   f'stroke="#e8830c" stroke-width="2.5" stroke-dasharray="6 4"/>')
    # legend
    out.append(f'<rect x="{ml}" y="{mt}" width="12" height="3" fill="#2f6df6"/>'
               f'<text x="{ml+18}" y="{mt+4}" font-size="11" fill="#1a2233">actual</text>')
    if forecast:
        out.append(f'<rect x="{ml+80}" y="{mt}" width="12" height="3" fill="#e8830c"/>'
                   f'<text x="{ml+98}" y="{mt+4}" font-size="11" fill="#1a2233">forecast</text>')
    out.append("</svg>")
    return "".join(out)


def _bar_chart(cats: list[tuple[str, float]], w: int = 760, h: int = 240) -> str:
    ml, mr, mt, mb = 64, 16, 16, 34
    pw, ph = w - ml - mr, h - mt - mb
    if not cats:
        return "<p>No data.</p>"
    ymax = max(v for _, v in cats) * 1.12 or 1
    n = len(cats)
    bw = pw / n * 0.6
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg">']
    for k in range(5):
        gy = mt + ph - k * ph / 4
        out.append(f'<line x1="{ml}" y1="{gy:.0f}" x2="{w-mr}" y2="{gy:.0f}" stroke="#e2e8f0"/>')
        out.append(f'<text x="{ml-8}" y="{gy+4:.0f}" text-anchor="end" font-size="11" '
                   f'fill="#5b6b82">{_fmt(ymax*k/4)}</text>')
    for i, (label, v) in enumerate(cats):
        cx = ml + (i + 0.5) * pw / n
        bh = (v / ymax) * ph
        out.append(f'<rect x="{cx-bw/2:.0f}" y="{mt+ph-bh:.0f}" width="{bw:.0f}" '
                   f'height="{bh:.0f}" rx="3" fill="#2f6df6"/>')
        out.append(f'<text x="{cx:.0f}" y="{h-12}" text-anchor="middle" font-size="11" '
                   f'fill="#1a2233">{html.escape(label)}</text>')
        out.append(f'<text x="{cx:.0f}" y="{mt+ph-bh-5:.0f}" text-anchor="middle" '
                   f'font-size="10" fill="#5b6b82">{_fmt(v)}</text>')
    out.append("</svg>")
    return "".join(out)


def _card(label: str, value: str, accent: str = "#2f6df6") -> str:
    return (f'<div class="card"><div class="cv" style="color:{accent}">{value}</div>'
            f'<div class="cl">{html.escape(label)}</div></div>')


_CSS = """
body{font:15px/1.5 -apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#1a2233;
max-width:880px;margin:32px auto;padding:0 24px;background:#fff}
h1{font-size:26px;margin:0 0 2px;border-bottom:3px solid #2f6df6;padding-bottom:10px}
.meta{color:#5b6b82;margin:0 0 22px}h2{font-size:17px;color:#2f6df6;margin:26px 0 8px}
.cards{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0}
.card{flex:1;min-width:150px;background:#f5f8ff;border:1px solid #e2e8f0;border-radius:10px;
padding:16px 18px}.cv{font-size:24px;font-weight:700}.cl{color:#5b6b82;font-size:13px;margin-top:2px}
.panel{border:1px solid #e2e8f0;border-radius:10px;padding:14px 16px;margin:10px 0}
"""


def build_html(engagement: Engagement) -> str:
    dcfg = engagement.config.get("dashboard", {}) or {}
    date_col = dcfg.get("date_col", "day")
    measure = dcfg.get("measure_col", "revenue")
    category = dcfg.get("category_col", "category")
    gold = dcfg.get("table") or f"{engagement.catalog}.{engagement.schema}.gold_daily_revenue"
    fc_table = f"{gold}_forecast"

    actual = [(str(r[0])[:10], float(r[1])) for r in _rows(
        f"SELECT `{date_col}`, SUM(`{measure}`) FROM {gold} GROUP BY 1 ORDER BY 1")]
    forecast = [(str(r[0])[:10], float(r[1])) for r in _rows(
        f"SELECT `{date_col}`, `{measure}` FROM {fc_table} WHERE kind='forecast' ORDER BY 1")]
    cats = [(str(r[0]), float(r[1])) for r in _rows(
        f"SELECT `{category}`, SUM(`{measure}`) FROM {gold} GROUP BY 1 ORDER BY 2 DESC")]
    regions = [(str(r[0]), float(r[1])) for r in _rows(
        f"SELECT region, SUM(`{measure}`) FROM {gold} GROUP BY 1 ORDER BY 2 DESC")]

    total = sum(v for _, v in actual)
    proj = sum(v for _, v in forecast)
    top_region = regions[0][0] if regions else "-"

    cards = "".join([
        _card(f"Total {measure}", _fmt(total)),
        _card("Days of data", str(len(actual))),
        _card(f"Projected next {len(forecast)}d", _fmt(proj), "#e8830c"),
        _card("Top region", top_region, "#0a7d33"),
    ])
    body = [
        f"<h1>{html.escape(engagement.client)} — Executive Dashboard</h1>",
        f'<p class="meta">Generated {date.today().isoformat()} · live from '
        f"<code>{html.escape(gold)}</code></p>",
        f'<div class="cards">{cards}</div>',
        f'<h2>Revenue trend & AI forecast</h2><div class="panel">'
        f'{_line_chart(actual, forecast)}</div>',
        f'<h2>Revenue by {category}</h2><div class="panel">{_bar_chart(cats)}</div>',
    ]
    return (f"<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>{html.escape(engagement.client)} Dashboard</title>"
            f"<style>{_CSS}</style></head><body>{''.join(body)}</body></html>")
