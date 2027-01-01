"""Deterministic execution of compiled calculation plans.

This module contains no GUI or physical-model dependency.  Component kernels
are supplied as callbacks, which lets the legacy backend and future native
kernels share the same scheduler.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from threading import Event
from typing import Callable, Optional, Tuple

from .planning import CalculationBlock, CalculationPlan


class ExecutionStatus(str, Enum):
    CONVERGED = "converged"
    NOT_CONVERGED = "not_converged"
    CANCELLED = "cancelled"
    FAILED = "failed"


class CancellationToken:
    """Thread-safe cooperative cancellation token."""

    def __init__(self) -> None:
        self._event = Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def raise_if_cancelled(self) -> None:
        if self.cancelled:
            raise ExecutionCancelled()


class ExecutionCancelled(RuntimeError):
    pass


@dataclass(frozen=True)
class ExecutionProgress:
    stage_index: int
    stage_count: int
    block_index: int
    block_count: int
    component_id: str = ""
    message: str = ""


@dataclass(frozen=True)
class BlockExecutionResult:
    component_ids: Tuple[str, ...]
    method: str
    converged: bool
    iterations: int = 1
    #: `None` -- et non `0.0` -- par defaut : un bloc qui ne calcule aucun
    #: residu n'en rapporte pas un nul. Le defaut a `0.0` faisait remonter
    #: « residu = 0 » jusqu'a l'IHM pour tout plan acyclique (invariant n.3
    #: de CLAUDE.md : jamais de statut de convergence non mesure).
    residual_norm: Optional[float] = None
    message: str = ""


@dataclass(frozen=True)
class ExecutionReport:
    status: ExecutionStatus
    evaluated_components: Tuple[str, ...]
    block_results: Tuple[BlockExecutionResult, ...]
    iterations: int
    residual_norm: Optional[float]
    failed_component: str = ""
    message: str = ""

    @property
    def converged(self) -> bool:
        return self.status is ExecutionStatus.CONVERGED


ComponentEvaluator = Callable[[str], None]
RecycleEvaluator = Callable[
    [CalculationBlock, CancellationToken, Optional[Callable[[ExecutionProgress], None]]],
    BlockExecutionResult,
]
ProgressCallback = Callable[[ExecutionProgress], None]


class PlanExecutor:
    """Execute stages in dependency order with cooperative cancellation."""

    def execute(
        self,
        plan: CalculationPlan,
        evaluate_component: ComponentEvaluator,
        evaluate_recycle: Optional[RecycleEvaluator] = None,
        cancellation: Optional[CancellationToken] = None,
        progress: Optional[ProgressCallback] = None,
    ) -> ExecutionReport:
        token = cancellation or CancellationToken()
        evaluated = []
        block_results = []
        failed_component = ""
        stage_count = len(plan.stages)

        try:
            for stage_index, stage in enumerate(plan.stages):
                token.raise_if_cancelled()
                block_count = len(stage.blocks)
                for block_index, block in enumerate(stage.blocks):
                    token.raise_if_cancelled()
                    if block.method == "single_pass":
                        for component_id in block.component_ids:
                            failed_component = component_id
                            if progress is not None:
                                progress(
                                    ExecutionProgress(
                                        stage_index=stage_index,
                                        stage_count=stage_count,
                                        block_index=block_index,
                                        block_count=block_count,
                                        component_id=component_id,
                                        message="evaluating",
                                    )
                                )
                            token.raise_if_cancelled()
                            evaluate_component(component_id)
                            evaluated.append(component_id)
                        block_results.append(
                            BlockExecutionResult(
                                component_ids=block.component_ids,
                                method=block.method,
                                # Un bloc sans coupure n'a aucune equation de
                                # point fixe a satisfaire : il est resolu par
                                # construction en une passe. Mais il ne MESURE
                                # aucun residu -- d'ou `residual_norm=None`.
                                converged=True,
                                residual_norm=None,
                            )
                        )
                    else:
                        if evaluate_recycle is None:
                            block_results.append(
                                BlockExecutionResult(
                                    component_ids=block.component_ids,
                                    method=block.method,
                                    converged=False,
                                    iterations=0,
                                    residual_norm=None,
                                    message="No recycle evaluator configured",
                                )
                            )
                            continue
                        failed_component = ",".join(block.component_ids)
                        result = evaluate_recycle(block, token, progress)
                        block_results.append(result)
                        evaluated.extend(block.component_ids)
        except ExecutionCancelled:
            return self._report(
                ExecutionStatus.CANCELLED,
                evaluated,
                block_results,
                failed_component=failed_component,
                message="Calculation cancelled",
            )
        except Exception as exc:
            return self._report(
                ExecutionStatus.FAILED,
                evaluated,
                block_results,
                failed_component=failed_component,
                message=str(exc),
            )

        status = (
            ExecutionStatus.CONVERGED
            if all(result.converged for result in block_results)
            else ExecutionStatus.NOT_CONVERGED
        )
        return self._report(status, evaluated, block_results)

    @staticmethod
    def _report(
        status: ExecutionStatus,
        evaluated,
        block_results,
        failed_component: str = "",
        message: str = "",
    ) -> ExecutionReport:
        # Iteration count describes convergence passes, not the number of blocks.
        # A purely acyclic plan is one pass regardless of its component count.
        iterations = max(
            (result.iterations for result in block_results),
            default=0,
        )
        residuals = [
            result.residual_norm
            for result in block_results
            if result.residual_norm is not None
        ]
        residual = max(residuals) if residuals else None
        return ExecutionReport(
            status=status,
            evaluated_components=tuple(evaluated),
            block_results=tuple(block_results),
            iterations=iterations,
            residual_norm=residual,
            failed_component=failed_component,
            message=message,
        )
