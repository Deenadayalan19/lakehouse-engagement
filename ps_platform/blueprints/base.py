"""Blueprint contract + registry."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..engagement.model import Engagement, Resource, SuccessCriterion

_REGISTRY: dict[str, "Blueprint"] = {}


class Blueprint(ABC):
    name: str

    @abstractmethod
    def resources(self, engagement: Engagement) -> list[Resource]:
        """Desired resources this blueprint wants to exist for the engagement."""

    def success_criteria(self, engagement: Engagement) -> list[SuccessCriterion]:
        """Criteria this blueprint promises (defaults to none)."""
        return []


def register(blueprint: "Blueprint") -> "Blueprint":
    _REGISTRY[blueprint.name] = blueprint
    return blueprint


def get_blueprint(name: str) -> "Blueprint":
    try:
        return _REGISTRY[name]
    except KeyError:
        raise KeyError(
            f"Unknown blueprint '{name}'. Available: {sorted(_REGISTRY)}"
        ) from None
