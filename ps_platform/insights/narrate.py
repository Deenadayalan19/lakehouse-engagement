"""Turn a DataProfile into an executive narrative via Databricks `ai_query`.

The prompt carries only the computed figures and instructs the model to ground
its findings in them. If the AI function isn't available, a deterministic
templated narrative is produced from the same figures so a report always renders.
"""
from __future__ import annotations

from ..drivers.sql import run_sql
from .forecast import ForecastResult
from .gather import DataProfile

# Batch-inference-capable foundation model served in the workspace.
DEFAULT_MODEL = "databricks-meta-llama-3-3-70b-instruct"


def _facts_block(client: str, p: DataProfile, forecast: ForecastResult | None) -> str:
    lines = [f"Client: {client}", f"Metric: {p.measure}"]
    if p.total is not None:
        lines.append(f"Total {p.measure}: {p.total:,.2f} over {p.days} days "
                     f"({p.date_min} to {p.date_max}); average per day "
                     f"{p.avg_per_day:,.2f}.")
    if forecast and forecast.ok and forecast.projected_total is not None:
        lines.append(f"AI forecast (Databricks ai_forecast) for the next "
                     f"{forecast.horizon_days} days: projected {p.measure} "
                     f"{forecast.projected_total:,.2f} "
                     f"(avg {forecast.projected_avg:,.2f}/day).")
    if p.by_dimension:
        lines.append(f"{p.dimension_name} breakdown: " +
                     "; ".join(f"{n} {v:,.0f}" for n, v in p.by_dimension))
    if p.by_category:
        lines.append("Category breakdown: " +
                     "; ".join(f"{n} {v:,.0f}" for n, v in p.by_category))
    if p.best_day and p.worst_day:
        lines.append(f"Best day {p.best_day[0]} ({p.best_day[1]:,.0f}); "
                     f"worst day {p.worst_day[0]} ({p.worst_day[1]:,.0f}).")
    d = p.trend_direction()
    if d and p.trend_first_half is not None:
        lines.append(f"Trend is {d} (first-half avg {p.trend_first_half:,.0f} "
                     f"vs second-half avg {p.trend_second_half:,.0f}).")
    return "\n".join(lines)


def _prompt(client: str, p: DataProfile, forecast: ForecastResult | None) -> str:
    return (
        "You are a senior Databricks analytics consultant writing the executive "
        "readout for a client proof-of-concept. Using ONLY the figures below, "
        "write a concise, confident summary in Markdown with exactly these parts:\n"
        "1. A two-sentence **headline** of what the data shows.\n"
        "2. **Key findings** — 3 bullets, each citing a specific number.\n"
        "3. **Outlook** — 1 bullet on the forecast, if a forecast figure is given.\n"
        "4. **Recommended next steps** — 2 bullets, concrete and actionable.\n"
        "Do not invent any numbers not present below. Be specific and business-focused.\n\n"
        f"FIGURES:\n{_facts_block(client, p, forecast)}"
    )


def _templated(client: str, p: DataProfile, forecast: ForecastResult | None) -> str:
    """Deterministic fallback narrative grounded in the same figures."""
    parts = [f"**{client}** — executive summary (generated)."]
    if p.total is not None:
        parts.append(f"Total {p.measure} of {p.total:,.2f} across {p.days} days "
                     f"(avg {p.avg_per_day:,.2f}/day).")
    tc = p.top_category_share()
    if tc:
        parts.append(f"Top category **{tc[0]}** contributes {tc[1]}% of {p.measure}.")
    td = p.top_dimension_share()
    if td:
        parts.append(f"Leading {p.dimension_name} is **{td[0]}** ({td[1]}%).")
    d = p.trend_direction()
    if d:
        parts.append(f"Overall trend is **{d}**.")
    if forecast and forecast.ok and forecast.projected_total is not None:
        parts.append(f"Projected next {forecast.horizon_days} days: "
                     f"**{forecast.projected_total:,.2f}**.")
    return " ".join(parts)


def narrate(client: str, profile: DataProfile,
            forecast: ForecastResult | None = None,
            model: str = DEFAULT_MODEL) -> tuple[str, str]:
    """Return (narrative_markdown, source) where source is the model name or
    'templated (fallback)'."""
    prompt = _prompt(client, profile, forecast).replace("'", "''")
    try:
        res = run_sql(f"SELECT ai_query('{model}', '{prompt}') AS insight")
        text = res.rows[0][0] if res.rows and res.rows[0] else ""
        if text and text.strip():
            return text.strip(), model
    except Exception:  # noqa: BLE001
        pass
    return _templated(client, profile, forecast), "templated (fallback)"
