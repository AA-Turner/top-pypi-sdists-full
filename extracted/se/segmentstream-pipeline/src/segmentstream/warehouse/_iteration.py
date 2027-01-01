"""Fixed-point execution keeps intermediate relations in the warehouse."""

from collections.abc import Callable
from typing import TYPE_CHECKING

import ibis.expr.types as ir

from segmentstream.warehouse._errors import WarehouseMaterializationError

if TYPE_CHECKING:
    from segmentstream.warehouse._resource import WarehouseResource


def iterate(
    warehouse: "WarehouseResource",
    initial: ir.Table,
    *,
    step: Callable[[ir.Table], ir.Table],
    changed: Callable[[ir.Table, ir.Table], ir.BooleanScalar],
    max_iterations: int,
) -> ir.Table:
    """Materialize each state and stop only after the caller's convergence check passes."""
    if type(max_iterations) is not int or max_iterations < 1:
        raise ValueError("max_iterations must be a positive integer.")
    current = warehouse.materialize_scratch(initial)
    for _ in range(max_iterations):
        expression = step(current)
        if not isinstance(expression, ir.Table) or expression.schema() != initial.schema():
            raise WarehouseMaterializationError("Iteration must preserve the initial table schema.")
        following = warehouse.materialize_scratch(expression)
        condition = changed(current, following)
        if not isinstance(condition, ir.BooleanScalar):
            raise WarehouseMaterializationError(
                "Iteration convergence must return a boolean scalar."
            )
        has_changes = warehouse.execute(condition)
        if has_changes is None:
            raise WarehouseMaterializationError("Iteration convergence returned NULL.")
        warehouse.release_scratch(current)
        current = following
        if not bool(has_changes):
            return current
    raise WarehouseMaterializationError(
        f"Warehouse iteration did not converge within {max_iterations} iterations."
    )
