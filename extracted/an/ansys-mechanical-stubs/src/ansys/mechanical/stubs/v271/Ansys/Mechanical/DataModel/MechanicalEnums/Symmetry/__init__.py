"""Symmetry module."""
from __future__ import annotations
from enum import Enum
import typing
if typing.TYPE_CHECKING:
    import Ansys


class CyclicProcedureType(Enum):
    """
    Specifies a cyclic procedure type used by the solver.
    """

    Cyclic = 3
    Multistage = 2
    ProgramControlled = 1
    Unspecified = 0

