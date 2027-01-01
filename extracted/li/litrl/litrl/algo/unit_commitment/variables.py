from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

import cvxpy as cp
import numpy as np

if TYPE_CHECKING:
    from typing_extensions import Self

    from litrl.algo.unit_commitment.interface import UnitCommitmentInput


@dataclass
class Variables:
    # The on/off decisions are constants once a plan has made them.
    commitment: cp.Variable | cp.Constant  # whether the generator is on
    startup: cp.Variable | cp.Constant  # whether the generator switches on at the start of the hour
    shutdown: cp.Variable | cp.Constant  # whether the generator switches off at the start of the hour
    output: cp.Variable  # MW
    lost_load: cp.Variable  # MW, per bus with a network
    line_flow: cp.Variable | None  # MW the row bus sends to the column bus; None without a network

    @classmethod
    def from_unit_commitment_input(cls: type[Self], unit_commitment_input: UnitCommitmentInput) -> Self:
        shape = (unit_commitment_input.horizon, unit_commitment_input.n_generators)
        horizon, network = unit_commitment_input.horizon, unit_commitment_input.network
        return cls(
            commitment=cp.Variable(shape, boolean=True, name="commitment"),
            startup=cp.Variable(shape, boolean=True, name="startup"),
            shutdown=cp.Variable(shape, boolean=True, name="shutdown"),
            output=cp.Variable(shape, nonneg=True, name="output"),
            lost_load=cp.Variable(
                horizon if network is None else (horizon, network.n_buses),
                nonneg=True,
                name="lost_load",
            ),
            line_flow=(
                None
                if network is None
                else cp.Variable((horizon, network.n_buses, network.n_buses), nonneg=True, name="line_flow")
            ),
        )

    @classmethod
    def as_planned(cls: type[Self], unit_commitment_input: UnitCommitmentInput, plan: Self) -> Self:
        """Make the variables that are left to decide once the generators are on or off as in the solved `plan`."""
        return replace(
            cls.from_unit_commitment_input(unit_commitment_input),
            commitment=cp.Constant(np.round(plan.commitment.value)),
            startup=cp.Constant(np.round(plan.startup.value)),
            shutdown=cp.Constant(np.round(plan.shutdown.value)),
        )
