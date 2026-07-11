"""Programmatic AI/BI (Lakeview) dashboards — the visual finale of a POC.

Builds a `serialized_dashboard` JSON (datasets + a page of widgets) and creates
then publishes a Lakeview dashboard over a Gold table — no manual drag-and-drop.
The serialized schema was reverse-engineered against the live API:

    {"datasets":[{"name","displayName","queryLines":[sql]}],
     "pages":[{"name","displayName","layout":[{"widget":{...},"position":{...}}]}]}
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from databricks.sdk.service.dashboards import Dashboard

from .connection import get_client
from .sql import default_warehouse_id


@dataclass
class DashboardInfo:
    dashboard_id: str
    display_name: str
    url: str


# Widgets follow the documented Lakeview schema: the primary query is named
# "main_query" and field names mirror their expression (e.g. "sum(revenue)"),
# which is what the encodings reference. A "frame" gives each widget a title.

def _query(dataset: str, fields: list[tuple[str, str]]) -> dict:
    return {"name": "main_query", "query": {
        "datasetName": dataset,
        "fields": [{"name": n, "expression": e} for n, e in fields],
        "disaggregated": False}}


def _frame(title: str) -> dict:
    return {"showTitle": True, "title": title}


def _counter(name: str, dataset: str, measure: str, label: str, pos: dict) -> dict:
    fn = f"sum({measure})"
    return {"widget": {"name": name,
        "queries": [_query(dataset, [(fn, f"SUM(`{measure}`)")])],
        "spec": {"version": 2, "widgetType": "counter",
                 "frame": _frame(label),
                 "encodings": {"value": {"fieldName": fn, "displayName": label}}}},
        "position": pos}


def _line(name: str, dataset: str, x: str, measure: str, y_label: str, pos: dict) -> dict:
    yn = f"sum({measure})"
    return {"widget": {"name": name,
        "queries": [_query(dataset, [(x, f"`{x}`"), (yn, f"SUM(`{measure}`)")])],
        "spec": {"version": 3, "widgetType": "line",
                 "frame": _frame(y_label),
                 "encodings": {"x": {"fieldName": x, "scale": {"type": "temporal"}, "displayName": x},
                               "y": {"fieldName": yn, "scale": {"type": "quantitative"}, "displayName": y_label}}}},
        "position": pos}


def _bar(name: str, dataset: str, x: str, measure: str, y_label: str, pos: dict) -> dict:
    yn = f"sum({measure})"
    return {"widget": {"name": name,
        "queries": [_query(dataset, [(x, f"`{x}`"), (yn, f"SUM(`{measure}`)")])],
        "spec": {"version": 3, "widgetType": "bar",
                 "frame": _frame(y_label),
                 "encodings": {"x": {"fieldName": x, "scale": {"type": "categorical"}, "displayName": x},
                               "y": {"fieldName": yn, "scale": {"type": "quantitative"}, "displayName": y_label}}}},
        "position": pos}


def _line_colored(name: str, dataset: str, x: str, measure: str, y_label: str,
                  color: str, pos: dict) -> dict:
    """A line split into colored series (e.g. actual vs. forecast)."""
    yn = f"sum({measure})"
    return {"widget": {"name": name,
        "queries": [_query(dataset, [(x, f"`{x}`"), (yn, f"SUM(`{measure}`)"), (color, f"`{color}`")])],
        "spec": {"version": 3, "widgetType": "line",
                 "frame": _frame(y_label),
                 "encodings": {"x": {"fieldName": x, "scale": {"type": "temporal"}, "displayName": x},
                               "y": {"fieldName": yn, "scale": {"type": "quantitative"}, "displayName": y_label},
                               "color": {"fieldName": color, "scale": {"type": "categorical"}, "displayName": color}}}},
        "position": pos}


def build_kpi_dashboard_spec(table: str, date_col: str, measure_col: str,
                             category_col: str, forecast_table: str | None = None) -> dict:
    """An executive view: KPI counter, trend line, category bar, and — when a
    forecast table is supplied — an actual-vs-forecast projection line."""
    datasets = [{"name": "ds", "displayName": "Gold", "queryLines": [f"SELECT * FROM {table}"]}]
    layout = [
        _counter("kpi", "ds", measure_col, f"Total {measure_col}",
                 {"x": 0, "y": 0, "width": 2, "height": 4}),
        _line("trend", "ds", date_col, measure_col, f"{measure_col} over time",
              {"x": 2, "y": 0, "width": 4, "height": 6}),
        _bar("by_cat", "ds", category_col, measure_col, f"{measure_col} by {category_col}",
             {"x": 0, "y": 4, "width": 2, "height": 6}),
    ]
    if forecast_table:
        datasets.append({"name": "fc", "displayName": "Forecast",
                         "queryLines": [f"SELECT * FROM {forecast_table}"]})
        layout.append(_line_colored(
            "forecast", "fc", date_col, measure_col,
            f"{measure_col} (actual vs forecast)", "kind",
            {"x": 2, "y": 6, "width": 4, "height": 6}))
    return {"datasets": datasets,
            "pages": [{"name": "overview", "displayName": "Overview", "layout": layout}]}


def find_dashboard_id(display_name: str) -> str | None:
    for d in get_client().lakeview.list():
        if d.display_name == display_name and d.lifecycle_state != "TRASHED":
            return d.dashboard_id
    return None


def create_kpi_dashboard(display_name: str, table: str, date_col: str,
                         measure_col: str, category_col: str,
                         warehouse_id: str | None = None, publish: bool = True,
                         forecast_table: str | None = None) -> DashboardInfo:
    """Create (idempotently) and publish a KPI dashboard over `table`."""
    w = get_client()
    wid = warehouse_id or default_warehouse_id()
    spec = build_kpi_dashboard_spec(table, date_col, measure_col, category_col,
                                    forecast_table=forecast_table)
    serialized = json.dumps(spec)

    existing = find_dashboard_id(display_name)
    if existing:
        d = w.lakeview.update(existing, dashboard=Dashboard(
            display_name=display_name, warehouse_id=wid, serialized_dashboard=serialized))
    else:
        d = w.lakeview.create(Dashboard(
            display_name=display_name, warehouse_id=wid, serialized_dashboard=serialized))
    if publish:
        # embed_credentials=True so the published dashboard can run its queries
        # for viewers (without it, the published view renders empty).
        w.lakeview.publish(d.dashboard_id, warehouse_id=wid, embed_credentials=True)
    return DashboardInfo(
        dashboard_id=d.dashboard_id, display_name=display_name,
        url=f"{w.config.host}/dashboardsv3/{d.dashboard_id}/published")


def trash_dashboard(dashboard_id: str) -> None:
    try:
        get_client().lakeview.trash(dashboard_id)
    except Exception:  # noqa: BLE001
        pass
