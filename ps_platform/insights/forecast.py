"""Predictive analytics via Databricks' native `ai_forecast` table function.

Turns the Gold time series into a forward projection with confidence bounds —
no model training, no external service. Used two ways: a headline projection in
the AI narrative, and a materialized actual-vs-forecast table the dashboard plots.

`ai_forecast(TABLE(obs), horizon => '<end-date>', time_col => 'ds', value_col => 'y')`
returns columns: ds, y_forecast, y_upper, y_lower.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from ..drivers.sql import run_sql


@dataclass
class ForecastResult:
    horizon_days: int
    rows: list[tuple[str, float, float, float]] = field(default_factory=list)  # ds, yhat, yhi, ylo
    projected_total: float | None = None
    projected_avg: float | None = None

    @property
    def ok(self) -> bool:
        return bool(self.rows)


def _obs_sql(table: str, date_col: str, measure_col: str) -> str:
    return (f"SELECT `{date_col}`::date AS ds, SUM(`{measure_col}`) AS y "
            f"FROM {table} GROUP BY 1")


def _horizon_date(table: str, date_col: str, horizon_days: int) -> str | None:
    rows = run_sql(f"SELECT max(`{date_col}`::date) FROM {table}").rows
    if not rows or rows[0][0] is None:
        return None
    try:
        maxd = date.fromisoformat(str(rows[0][0])[:10])
    except ValueError:
        return None
    return (maxd + timedelta(days=horizon_days)).isoformat()


def forecast_series(table: str, date_col: str = "day", measure_col: str = "revenue",
                    horizon_days: int = 7) -> ForecastResult:
    """Forecast the measure `horizon_days` beyond the last observation."""
    res = ForecastResult(horizon_days=horizon_days)
    hd = _horizon_date(table, date_col, horizon_days)
    if not hd:
        return res
    obs = _obs_sql(table, date_col, measure_col)
    try:
        rows = run_sql(
            f"SELECT ds, y_forecast, y_upper, y_lower "
            f"FROM ai_forecast(TABLE({obs}), horizon => '{hd}', "
            f"time_col => 'ds', value_col => 'y') ORDER BY ds").rows
    except Exception:  # noqa: BLE001
        return res
    res.rows = [(str(r[0]), float(r[1]), float(r[2]), float(r[3]))
                for r in rows if r[1] is not None]
    if res.rows:
        res.projected_total = round(sum(r[1] for r in res.rows), 2)
        res.projected_avg = round(res.projected_total / len(res.rows), 2)
    return res


def materialize_forecast(gold_table: str, out_table: str, date_col: str = "day",
                         measure_col: str = "revenue", horizon_days: int = 7) -> bool:
    """Build a combined actual+forecast table (`kind` column) for the dashboard.
    Returns True if a forecast was produced."""
    hd = _horizon_date(gold_table, date_col, horizon_days)
    if not hd:
        return False
    obs = _obs_sql(gold_table, date_col, measure_col)
    sql = (
        f"CREATE OR REPLACE TABLE {out_table} AS "
        f"SELECT ds AS day, ROUND(y, 2) AS {measure_col}, "
        f"CAST(NULL AS DOUBLE) AS upper, CAST(NULL AS DOUBLE) AS lower, "
        f"'actual' AS kind FROM ({obs}) "
        f"UNION ALL "
        f"SELECT ds, ROUND(y_forecast, 2), ROUND(y_upper, 2), ROUND(y_lower, 2), "
        f"'forecast' FROM ai_forecast(TABLE({obs}), horizon => '{hd}', "
        f"time_col => 'ds', value_col => 'y')"
    )
    try:
        run_sql(sql)
        return True
    except Exception:  # noqa: BLE001
        return False
