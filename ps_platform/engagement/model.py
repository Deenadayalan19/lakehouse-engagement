"""Declarative engagement model — loaded from a client's engagement.yaml."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class SuccessCriterion:
    """A measurable SOW goal, expressed so it can be checked automatically."""
    id: str
    description: str
    expectation: str                 # human-readable expected outcome
    check_sql: str | None = None     # optional SQL whose result proves the goal


@dataclass
class Resource:
    """One desired thing in the client workspace, emitted by a blueprint.

    ``id`` is a stable logical key used for idempotent diffing against state.
    ``reason`` ties the resource back to a client requirement (PS traceability).
    """
    kind: str                        # create_schema | deploy_notebook | create_pipeline | apply_grant ...
    id: str
    params: dict
    reason: str


@dataclass
class Engagement:
    client: str
    slug: str
    catalog: str
    schema: str
    blueprints: list[str]
    requirements: list[str] = field(default_factory=list)
    success_criteria: list[SuccessCriterion] = field(default_factory=list)
    config: dict = field(default_factory=dict)   # blueprint-specific parameters
    connection: dict = field(default_factory=dict)  # target workspace: {profile: <name>}
    root: Path | None = None         # engagement folder (holds state.json, audit.log)

    @property
    def profile(self) -> str | None:
        """Connection profile this engagement targets (None -> .env default)."""
        return self.connection.get("profile")

    @classmethod
    def load(cls, path: str | Path) -> "Engagement":
        path = Path(path)
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        criteria = [SuccessCriterion(**c) for c in data.get("success_criteria", [])]
        return cls(
            client=data["client"],
            slug=data["slug"],
            catalog=data["catalog"],
            schema=data["schema"],
            blueprints=data.get("blueprints", []),
            requirements=data.get("requirements", []),
            success_criteria=criteria,
            config=data.get("config", {}),
            connection=data.get("connection", {}) or {},
            root=path.parent,
        )
