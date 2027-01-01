"""Calculation-plan contracts.

The plan separates physical connectivity from execution dependencies.  A
frontend may add order constraints (the equivalent of ProSim information
streams) without creating a fake material or energy connection.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Tuple

from .domain import PortRef


class PlanningError(ValueError):
    """Raised when user-imposed execution constraints are inconsistent."""


@dataclass(frozen=True)
class OrderConstraint:
    before_component: str
    after_component: str
    reason: str = "user"

    def __post_init__(self) -> None:
        if self.before_component == self.after_component:
            raise PlanningError("An order constraint cannot target the same component")


@dataclass(frozen=True)
class TearConnection:
    source: PortRef
    target: PortRef


@dataclass(frozen=True)
class CalculationBlock:
    """A group that must be treated as one scheduling unit."""

    component_ids: Tuple[str, ...]
    method: str
    tear_connections: Tuple[TearConnection, ...] = ()

    @property
    def is_cyclic(self) -> bool:
        return self.method != "single_pass"


@dataclass(frozen=True)
class CalculationStage:
    """Blocks in one stage have no dependency between one another."""

    blocks: Tuple[CalculationBlock, ...]

    @property
    def parallel(self) -> bool:
        return len(self.blocks) > 1


@dataclass(frozen=True)
class CalculationPlan:
    stages: Tuple[CalculationStage, ...]
    order_constraints: Tuple[OrderConstraint, ...] = ()

    @property
    def execution_order(self) -> Tuple[str, ...]:
        return tuple(
            component_id
            for stage in self.stages
            for block in stage.blocks
            for component_id in block.component_ids
        )

    @property
    def cyclic_components(self) -> Tuple[str, ...]:
        return tuple(
            component_id
            for stage in self.stages
            for block in stage.blocks
            if block.is_cyclic
            for component_id in block.component_ids
        )

    @property
    def tear_connections(self) -> Tuple[TearConnection, ...]:
        return tuple(
            tear
            for stage in self.stages
            for block in stage.blocks
            for tear in block.tear_connections
        )
