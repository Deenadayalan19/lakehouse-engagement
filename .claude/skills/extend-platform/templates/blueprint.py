"""<One-line description of the capability this blueprint encodes.>

Explain the PS-standard pattern it captures and any composition notes.

Config (engagement.yaml -> config.<key>):
    <param>: <what it controls>   (default <x>)
"""
from __future__ import annotations

from ..engagement.model import Engagement, Resource, SuccessCriterion
from .base import Blueprint, register


class MyCapability(Blueprint):
    name = "my_capability"          # unique; used in engagement.yaml `blueprints:`

    def _cfg(self, e: Engagement) -> dict:
        cfg = dict(e.config.get("my_capability", {}))
        cfg.setdefault("example", "default")
        return cfg

    def resources(self, e: Engagement) -> list[Resource]:
        c = self._cfg(e)
        fq = f"{e.catalog}.{e.schema}"
        # Emit desired resources. Use a PREFIXED id (schema:/table:/function:/...)
        # so drift probing and teardown work. `reason` ties it to a requirement.
        return [
            Resource(
                kind="run_sql",                       # or create_schema/deploy_notebook/create_pipeline
                id=f"table:{fq}.my_table",
                params={"statement": f"CREATE OR REPLACE TABLE {fq}.my_table AS SELECT 1 AS x"},
                reason="<why this exists, tied to a client requirement>",
            ),
        ]

    def success_criteria(self, e: Engagement) -> list[SuccessCriterion]:
        return [
            SuccessCriterion(
                id="my_capability_ready",
                description="<what proves this capability works>",
                expectation="<expected outcome>",
                check_sql=f"SELECT count(*) AS n FROM {e.catalog}.{e.schema}.my_table",
            ),
        ]


register(MyCapability())
# Remember: import this module in ps_platform/blueprints/__init__.py
