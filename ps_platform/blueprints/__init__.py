"""Blueprints — opinionated Professional-Services accelerators.

A blueprint encodes a best-practice pattern (a streaming medallion lakehouse, a
UC governance baseline, FinOps guardrails) as (a) the desired resources it emits
and (b) the success criteria it promises. This is where PS expertise is codified
so an engagement is repeatable rather than bespoke.
"""
from . import lakehouse_medallion  # noqa: F401  (registers the blueprint)
from . import uc_governance         # noqa: F401  (registers the blueprint)
from . import perf_lab              # noqa: F401  (registers the blueprint)
from . import chaos_drills          # noqa: F401  (registers the blueprint)
from . import poc_synthetic         # noqa: F401  (registers the blueprint)
from . import lakehouse_monitoring  # noqa: F401  (registers the blueprint)
