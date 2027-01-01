"""Versioned solver request/result contracts."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Tuple

from .domain import KeyValues, SystemModel, freeze_mapping, thaw_mapping


class SolveStatus(str, Enum):
    CONVERGED = "converged"
    NOT_CONVERGED = "not_converged"
    INVALID_MODEL = "invalid_model"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass(frozen=True)
class SolveRequest:
    model: SystemModel
    generation: int = 0
    options: KeyValues = ()
    previous_state: KeyValues = ()

    @classmethod
    def create(
        cls,
        model: SystemModel,
        generation: int = 0,
        options: Optional[Mapping[str, Any]] = None,
        previous_state: Optional[Mapping[str, Any]] = None,
    ) -> "SolveRequest":
        return cls(
            model=model,
            generation=int(generation),
            options=freeze_mapping(options),
            previous_state=freeze_mapping(previous_state),
        )


@dataclass(frozen=True)
class ComponentResult:
    component_id: str
    values: KeyValues = ()
    valid: bool = True
    message: str = ""

    @classmethod
    def create(
        cls,
        component_id: str,
        values: Optional[Mapping[str, Any]] = None,
        valid: bool = True,
        message: str = "",
    ) -> "ComponentResult":
        return cls(
            component_id=str(component_id),
            values=freeze_mapping(values),
            valid=bool(valid),
            message=str(message),
        )

    def value_dict(self) -> Dict[str, Any]:
        return thaw_mapping(self.values)


@dataclass(frozen=True)
class SolveResult:
    generation: int
    status: SolveStatus
    component_results: Tuple[ComponentResult, ...] = ()
    iterations: int = 0
    residual_norm: Optional[float] = None
    message: str = ""
    state: KeyValues = ()

    @property
    def converged(self) -> bool:
        return self.status is SolveStatus.CONVERGED

    def results_by_component(self) -> Dict[str, ComponentResult]:
        return {result.component_id: result for result in self.component_results}
