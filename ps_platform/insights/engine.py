"""Orchestrate the AI Insight Engine: profile the Gold layer, then narrate it."""
from __future__ import annotations

from dataclasses import dataclass

from ..engagement.model import Engagement
from . import forecast as fc
from . import gather, narrate
from .forecast import ForecastResult
from .gather import DataProfile


@dataclass
class Insights:
    profile: DataProfile
    narrative_md: str
    source: str          # model name, or "templated (fallback)"
    forecast: ForecastResult | None = None


def generate_insights(engagement: Engagement, model: str | None = None) -> Insights:
    """Profile the engagement's Gold table, forecast it, and narrate both."""
    dcfg = engagement.config.get("dashboard", {}) or {}
    icfg = engagement.config.get("insights", {}) or {}
    table = (icfg.get("table") or dcfg.get("table")
             or f"{engagement.catalog}.{engagement.schema}.gold_daily_revenue")
    date_col = dcfg.get("date_col", "day")
    measure_col = dcfg.get("measure_col", "revenue")
    profile = gather.profile_gold(
        table, date_col=date_col, measure_col=measure_col,
        category_col=dcfg.get("category_col", "category"),
        dimension_col=icfg.get("dimension_col", "region"))
    forecast = fc.forecast_series(
        table, date_col, measure_col,
        horizon_days=int(icfg.get("forecast_days", 7)))
    text, source = narrate.narrate(
        engagement.client, profile, forecast=forecast,
        model=model or icfg.get("model", narrate.DEFAULT_MODEL))
    return Insights(profile=profile, narrative_md=text, source=source,
                    forecast=forecast)
