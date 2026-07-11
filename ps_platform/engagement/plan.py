"""Planner: diff desired blueprint resources against state -> an approvable Plan.

Pure and side-effect-free. It never mutates the workspace; it only decides what
*would* change. This is the safety gate that makes the platform PS-grade.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from . import drift
from .model import Engagement, Resource
from .state import EngagementState
from ..blueprints.base import get_blueprint


class Change(str, Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    NOOP = "NOOP"


@dataclass
class Action:
    change: Change
    resource: Resource
    drift: bool = False       # state claims it exists but the workspace disagrees
    note: str = ""            # human explanation (adoption, drift, ...)


@dataclass
class Plan:
    engagement: str
    actions: list[Action]

    @property
    def mutating(self) -> list[Action]:
        return [a for a in self.actions if a.change is not Change.NOOP]

    @property
    def drifted(self) -> list[Action]:
        return [a for a in self.actions if a.drift]

    def render(self) -> str:
        symbol = {Change.CREATE: "+", Change.UPDATE: "~", Change.NOOP: "="}
        drift_line = (f", {len(self.drifted)} drifted" if self.drifted else "")
        lines = [f"Plan for engagement: {self.engagement}",
                 f"  {len(self.mutating)} to apply, "
                 f"{len(self.actions) - len(self.mutating)} unchanged{drift_line}", ""]
        for a in self.actions:
            r = a.resource
            flag = " (DRIFT)" if a.drift else ""
            lines.append(f"  {symbol[a.change]} [{a.change.value:6}] {r.kind:16} {r.id}{flag}")
            lines.append(f"        - why: {r.reason}")
            if a.note:
                lines.append(f"        - note: {a.note}")
        return "\n".join(lines)


def _reconcile(prev: dict | None, params: dict,
               live: bool | None) -> tuple[Change, bool, str]:
    """Decide the change for one resource from (recorded state, desired, live existence)."""
    if prev is None:
        if live is True:
            return Change.NOOP, False, "already exists in workspace — will adopt into state"
        return Change.CREATE, False, ""
    # We have a state record for this resource.
    if live is False:
        return Change.CREATE, True, "present in state but MISSING in workspace — will recreate"
    if prev != params:
        return Change.UPDATE, False, ""
    return Change.NOOP, False, ""


def build_plan(engagement: Engagement, state: EngagementState,
               live: bool = False) -> Plan:
    """Compute the plan by expanding blueprints and diffing against state.

    With ``live=True`` each resource is also probed against the actual workspace,
    so the plan reflects reality (drift, already-present resources), not just the
    local state file. ``live=False`` keeps planning fully offline.
    """
    actions: list[Action] = []
    for bp_name in engagement.blueprints:
        blueprint = get_blueprint(bp_name)
        for resource in blueprint.resources(engagement):
            prev = state.get(resource.id)
            live_exists = drift.exists(resource) if live else None
            change, drifted, note = _reconcile(prev, resource.params, live_exists)
            actions.append(Action(change=change, resource=resource,
                                  drift=drifted, note=note))
    return Plan(engagement=engagement.slug, actions=actions)
