"""Lakehouse Monitoring accelerator: data-quality profiling + drift on the Gold layer.

Provisions a Databricks Lakehouse Monitor on the engagement's Gold table.
Databricks then generates profile + drift metric tables and a monitoring dashboard
that a small team can watch after handover — the "operate it in production" story.

Config (engagement.yaml -> config.monitoring):
    table: table to monitor (default '<catalog>.<schema>.gold_daily_revenue')
"""
from __future__ import annotations

from ..engagement.model import Engagement, Resource, SuccessCriterion
from .base import Blueprint, register


class LakehouseMonitoring(Blueprint):
    name = "lakehouse_monitoring"

    def resources(self, e: Engagement) -> list[Resource]:
        cfg = e.config.get("monitoring", {}) or {}
        table = cfg.get("table") or f"{e.catalog}.{e.schema}.gold_daily_revenue"
        return [
            Resource(
                kind="create_monitor",
                id=f"monitor:{table}",
                params={"table": table,
                        "output_schema": f"{e.catalog}.{e.schema}",
                        "assets_dir": f"/Shared/ps_platform/{e.slug}/monitoring"},
                reason="Data-quality monitoring (profile + drift) on the Gold table",
            ),
        ]

    def success_criteria(self, e: Engagement) -> list[SuccessCriterion]:
        # The monitor's first refresh is asynchronous, so metric tables may not
        # exist immediately; treat monitor presence as a manual attestation.
        return [
            SuccessCriterion(
                id="monitoring_enabled",
                description="Lakehouse Monitor is provisioned on the Gold table",
                expectation="monitor exists (profile/drift metrics + dashboard)",
            ),
        ]


register(LakehouseMonitoring())
