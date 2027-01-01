from __future__ import annotations

from typing import TYPE_CHECKING

import cvxpy as cp
import numpy as np

from litrl.algo.unit_commitment.interface import Results, UnitCommitmentInput
from litrl.algo.unit_commitment.objective import Costs
from litrl.algo.unit_commitment.variables import Variables

if TYPE_CHECKING:
    import numpy.typing as npt
    from typing_extensions import Self

    from litrl.algo.unit_commitment.interface import Network


def _trailing_window(horizon: int, length: int) -> npt.NDArray[np.float64]:
    """Matrix that sums, for each hour, the `length` hours that end with it."""
    hours = np.arange(horizon)
    hours_before = hours[:, np.newaxis] - hours[np.newaxis, :]
    return ((hours_before >= 0) & (hours_before < length)).astype(np.float64)


class UnitCommitmentMILP:
    """Plan which generators run and how much they produce, as a mixed-integer linear program."""

    @staticmethod
    def _output_range(variables: Variables, unit_commitment_input: UnitCommitmentInput) -> list[cp.Constraint]:
        max_output = np.nan_to_num(unit_commitment_input.max_output)
        return [
            variables.output >= cp.multiply(variables.commitment, unit_commitment_input.min_output[np.newaxis, :]),
            variables.output <= cp.multiply(variables.commitment, max_output[np.newaxis, :]),
        ]

    @staticmethod
    def _no_generator(variables: Variables, unit_commitment_input: UnitCommitmentInput) -> cp.Constraint:
        return cp.multiply(variables.commitment, ~unit_commitment_input.has_generator[np.newaxis, :]) == 0

    @staticmethod
    def _lost_load(variables: Variables, unit_commitment_input: UnitCommitmentInput) -> cp.Constraint:
        return variables.lost_load >= unit_commitment_input.demand - cp.sum(variables.output, axis=1)

    @staticmethod
    def _network(
        variables: Variables,
        line_flow: cp.Variable,
        unit_commitment_input: UnitCommitmentInput,
        network: Network,
    ) -> dict[str, cp.Constraint]:
        """Serve the demand of each bus with what is produced there and what the lines bring."""
        demand = unit_commitment_input.demand
        leaving = cp.sum(line_flow, axis=2) - cp.sum(line_flow, axis=1)
        return {
            "lost_load": variables.lost_load >= demand - variables.output + leaving,
            "lost_load_within_demand": variables.lost_load <= demand,
            "line_capacity": line_flow <= network.capacity[np.newaxis, :, :],
        }

    @staticmethod
    def _transition_function(variables: Variables, unit_commitment_input: UnitCommitmentInput) -> list[cp.Constraint]:
        return [
            variables.commitment[0] - unit_commitment_input.running == variables.startup[0] - variables.shutdown[0],
            variables.commitment[1:] - variables.commitment[:-1] == variables.startup[1:] - variables.shutdown[1:],
        ]

    @staticmethod
    def _initial_state(variables: Variables, unit_commitment_input: UnitCommitmentInput) -> cp.Constraint:
        """Keep a generator that switched before the first hour as it is until its minimum time has passed."""
        minimum_hours = np.where(
            unit_commitment_input.running,
            unit_commitment_input.min_up,
            unit_commitment_input.min_down,
        )
        hours_left = minimum_hours - np.abs(unit_commitment_input.hours_since_switch)
        held = np.arange(unit_commitment_input.horizon)[:, np.newaxis] < hours_left[np.newaxis, :]
        return cp.multiply(variables.commitment, held) == held * unit_commitment_input.running[np.newaxis, :]

    @staticmethod
    def _minimum_up_time(variables: Variables, unit_commitment_input: UnitCommitmentInput) -> list[cp.Constraint]:
        return [
            _trailing_window(unit_commitment_input.horizon, min_up) @ variables.startup[:, generator]
            <= variables.commitment[:, generator]
            for generator, min_up in enumerate(unit_commitment_input.min_up)
        ]

    @staticmethod
    def _minimum_down_time(variables: Variables, unit_commitment_input: UnitCommitmentInput) -> list[cp.Constraint]:
        return [
            _trailing_window(unit_commitment_input.horizon, min_down) @ variables.shutdown[:, generator]
            <= 1 - variables.commitment[:, generator]
            for generator, min_down in enumerate(unit_commitment_input.min_down)
        ]

    @classmethod
    def _get_constraints(
        cls: type[Self],
        variables: Variables,
        unit_commitment_input: UnitCommitmentInput,
    ) -> dict[str, cp.Constraint]:
        minimum_output, maximum_output = cls._output_range(variables, unit_commitment_input)
        initial_transition, transition_function = cls._transition_function(variables, unit_commitment_input)
        constraints: dict[str, cp.Constraint] = {
            "minimum_output": minimum_output,
            "maximum_output": maximum_output,
            "no_generator": cls._no_generator(variables, unit_commitment_input),
            "initial_transition": initial_transition,
            "transition_function": transition_function,
            "initial_state": cls._initial_state(variables, unit_commitment_input),
        }
        network, line_flow = unit_commitment_input.network, variables.line_flow
        if network is None or line_flow is None:
            constraints["lost_load"] = cls._lost_load(variables, unit_commitment_input)
        else:
            constraints.update(cls._network(variables, line_flow, unit_commitment_input, network))
        for generator, constraint in enumerate(cls._minimum_up_time(variables, unit_commitment_input)):
            constraints[f"minimum_up_time_{generator}"] = constraint
        for generator, constraint in enumerate(cls._minimum_down_time(variables, unit_commitment_input)):
            constraints[f"minimum_down_time_{generator}"] = constraint
        return constraints

    @classmethod
    def _marginal_cost(
        cls: type[Self],
        plan: Variables,
        unit_commitment_input: UnitCommitmentInput,
    ) -> npt.NDArray[np.float64]:
        """Price the demand in the linear program that is left once the generators are on or off as in `plan`."""
        variables = Variables.as_planned(unit_commitment_input, plan)
        constraints = cls._get_constraints(variables, unit_commitment_input)
        costs = Costs.from_variables(variables, unit_commitment_input)
        cp.Problem(costs.minimize(), constraints=list(constraints.values())).solve(solver=cp.HIGHS)
        marginal_cost: npt.NDArray[np.float64] = constraints["lost_load"].dual_value
        if "lost_load_within_demand" in constraints:
            # One more MW demanded can also be lost, which the limit on the lost load prices separately.
            marginal_cost = marginal_cost - constraints["lost_load_within_demand"].dual_value
        return marginal_cost

    @classmethod
    def optimize(cls: type[Self], unit_commitment_input: UnitCommitmentInput) -> Results:
        variables = Variables.from_unit_commitment_input(unit_commitment_input)
        constraints = cls._get_constraints(variables, unit_commitment_input)
        costs = Costs.from_variables(variables, unit_commitment_input)
        problem = cp.Problem(costs.minimize(), constraints=list(constraints.values()))
        objective_value = problem.solve(solver=cp.HIGHS)
        line_flow = None if variables.line_flow is None else variables.line_flow.value
        return Results(
            commitment=variables.commitment.value > 0.5,  # noqa: PLR2004  # the solver returns 0 or 1 up to a tolerance
            output=variables.output.value,
            lost_load=variables.lost_load.value,
            line_flow=None if line_flow is None else line_flow - line_flow.transpose(0, 2, 1),
            marginal_cost=cls._marginal_cost(variables, unit_commitment_input),
            costs=costs,
            objective_value=objective_value,
        )
