"""Frontend-independent core API for EnergySystemModels.

This package is intentionally free of GUI imports.  Existing public packages
(`ThermodynamicCycles`, `PyqtSimulator`, …) remain available during the
incremental migration.
"""

from .domain import (
    BoundaryCondition,
    ComponentSpec,
    ConnectionSpec,
    PortRef,
    SystemModel,
)
from .journal import activer_journal, desactiver_journal
from .results import ComponentResult, SolveRequest, SolveResult, SolveStatus
from .solver import (
    HydraulicSteadyStateSolver,
    KernelSequentialSolver,
    Solver,
    ValidationSolver,
)
from .planning import (
    CalculationBlock,
    CalculationPlan,
    CalculationStage,
    OrderConstraint,
    PlanningError,
    TearConnection,
)
from .execution import (
    BlockExecutionResult,
    CancellationToken,
    ExecutionProgress,
    ExecutionReport,
    ExecutionStatus,
    PlanExecutor,
)

__all__ = [
    "BoundaryCondition",
    "BlockExecutionResult",
    "CancellationToken",
    "CalculationBlock",
    "CalculationPlan",
    "CalculationStage",
    "ComponentResult",
    "ComponentSpec",
    "ConnectionSpec",
    "ExecutionProgress",
    "ExecutionReport",
    "ExecutionStatus",
    "HydraulicSteadyStateSolver",
    "KernelSequentialSolver",
    "PortRef",
    "OrderConstraint",
    "PlanningError",
    "PlanExecutor",
    "SolveRequest",
    "SolveResult",
    "SolveStatus",
    "Solver",
    "SystemModel",
    "TearConnection",
    "ValidationSolver",
    "activer_journal",
    "desactiver_journal",
]

__version__ = "20260727001"
