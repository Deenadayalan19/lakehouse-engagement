"""Orchestrates a full assessment: inventory -> detectors -> Assessment."""
from __future__ import annotations

from . import detectors, inventory
from .model import Assessment


def assess(catalog: str, schema: str | None = None,
           use_ai: bool = False) -> Assessment:
    """Scan a catalog (optionally one schema) and return a ranked Assessment.
    ``use_ai`` upgrades PII detection to semantic ai_classify classification."""
    scope = f"{catalog}.{schema}" if schema else f"{catalog}.*"
    tables, notes = inventory.scan(catalog, schema)
    findings, cost_note = detectors.run_all(tables, catalog, use_ai=use_ai)
    if use_ai:
        notes.append("PII detection used semantic ai_classify (AI-powered).")
    return Assessment(
        scope=scope,
        tables=tables,
        findings=findings,
        cost_note=cost_note,
        notes=notes,
    )
