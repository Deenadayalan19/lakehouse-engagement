"""Profile a Gold table with analytical SQL — the facts the AI narrates over.

Pure read-only aggregation. Everything the model is later asked to reason about
comes from here, so the narrative stays grounded in real numbers (no invented
figures). Degrades gracefully: any metric that can't be computed is simply omitted.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..drivers.sql import run_sql


@dataclass
class DataProfile:
    table: str
    measure: str
    total: float | None = None
    days: int | None = None
    date_min: str | None = None
    date_max: str | None = None
    avg_per_day: float | None = None
    by_category: list[tuple[str, float]] = field(default_factory=list)
    by_dimension: list[tuple[str, float]] = field(default_factory=list)
    dimension_name: str | None = None
    best_day: tuple[str, float] | None = None
    worst_day: tuple[str, float] | None = None
    trend_first_half: float | None = None
    trend_second_half: float | None = None

    def top_category_share(self) -> tuple[str, float] | None:
        if not self.by_category or not self.total:
            return None
        name, val = self.by_category[0]
        return name, round(100 * val / self.total, 1)

    def top_dimension_share(self) -> tuple[str, float] | None:
        if not self.by_dimension or not self.total:
            return None
        name, val = self.by_dimension[0]
        return name, round(100 * val / self.total, 1)

    def trend_direction(self) -> str | None:
        if self.trend_first_half is None or self.trend_second_half is None:
            return None
        if self.trend_first_half == 0:
            return "flat"
        delta = (self.trend_second_half - self.trend_first_half) / self.trend_first_half
        if delta > 0.05:
            return "rising"
        if delta < -0.05:
            return "declining"
        return "flat"


def _rows(sql: str):
    try:
        return run_sql(sql).rows
    except Exception:  # noqa: BLE001
        return []


def profile_gold(table: str, date_col: str = "day", measure_col: str = "revenue",
                 category_col: str = "category", dimension_col: str | None = "region"
                 ) -> DataProfile:
    p = DataProfile(table=table, measure=measure_col)

    head = _rows(
        f"SELECT ROUND(SUM(`{measure_col}`),2), COUNT(DISTINCT `{date_col}`), "
        f"MIN(`{date_col}`), MAX(`{date_col}`) FROM {table}")
    if head and head[0][0] is not None:
        p.total = float(head[0][0]); p.days = int(head[0][1])
        p.date_min, p.date_max = str(head[0][2]), str(head[0][3])
        if p.days:
            p.avg_per_day = round(p.total / p.days, 2)

    p.by_category = [(str(r[0]), float(r[1])) for r in _rows(
        f"SELECT `{category_col}`, ROUND(SUM(`{measure_col}`),2) v FROM {table} "
        f"GROUP BY `{category_col}` ORDER BY v DESC")]

    if dimension_col:
        p.dimension_name = dimension_col
        p.by_dimension = [(str(r[0]), float(r[1])) for r in _rows(
            f"SELECT `{dimension_col}`, ROUND(SUM(`{measure_col}`),2) v FROM {table} "
            f"GROUP BY `{dimension_col}` ORDER BY v DESC")]

    by_day = _rows(
        f"SELECT `{date_col}`, ROUND(SUM(`{measure_col}`),2) v FROM {table} "
        f"GROUP BY `{date_col}` ORDER BY v DESC")
    if by_day:
        p.best_day = (str(by_day[0][0]), float(by_day[0][1]))
        p.worst_day = (str(by_day[-1][0]), float(by_day[-1][1]))

    trend = _rows(
        f"WITH d AS (SELECT `{date_col}` dt, SUM(`{measure_col}`) r FROM {table} GROUP BY `{date_col}`), "
        f"o AS (SELECT r, row_number() OVER (ORDER BY dt) rn, count(*) OVER () c FROM d) "
        f"SELECT ROUND(AVG(CASE WHEN rn <= c/2.0 THEN r END),2), "
        f"ROUND(AVG(CASE WHEN rn > c/2.0 THEN r END),2) FROM o")
    if trend and trend[0][0] is not None:
        p.trend_first_half = float(trend[0][0])
        p.trend_second_half = float(trend[0][1])
    return p
