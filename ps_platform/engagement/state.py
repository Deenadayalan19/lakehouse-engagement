"""Engagement state manifest + audit log (per client, on disk).

State records the params last applied for each resource id, enabling idempotent
re-runs and drift detection. Audit records every mutation with a timestamp.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class EngagementState:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.path = self.root / "state.json"
        self.audit_path = self.root / "audit.log"
        self.resources: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            self.resources = json.loads(self.path.read_text(encoding="utf-8"))

    def get(self, resource_id: str) -> dict | None:
        return self.resources.get(resource_id)

    def record(self, resource_id: str, params: dict) -> None:
        self.resources[resource_id] = params
        self.save()

    def save(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.resources, indent=2), encoding="utf-8")

    def audit(self, message: str) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.audit_path.open("a", encoding="utf-8") as f:
            f.write(f"{ts}  {message}\n")
