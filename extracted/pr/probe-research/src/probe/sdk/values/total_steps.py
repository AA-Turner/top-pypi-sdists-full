"""A run's total steps (the step of its last logged point) as the whole number the server takes, checked before any
request."""

from __future__ import annotations

from numbers import Real

from .. import errors

#: The server's bound (`TotalSteps`, app/runs/schemas.py): a JSON number holds it exactly.
MAX_TOTAL_STEPS = 2**53 - 1


def to_total_steps(value: float) -> int:
    """``value`` as a step from 1 to `MAX_TOTAL_STEPS`; a whole float (`1500.0`) is one. Anything else is a
    `BadArgument`, so `probe.init()` drops it with a warning and the run still records."""
    total = read_total_steps(value)
    if total is None:
        raise errors.BadArgument(
            f"{value!r} is not a step. Pass the run's last step: a whole number, 1 or more", argument="total_steps"
        )
    return total


def read_total_steps(value: object) -> int | None:
    """``value`` as a step, or None when it is none (None, 0, -1, inf, a bool, a number that is not whole): an
    integration sends its trainer's count only when it has one. NumPy's numbers are numbers here."""
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    return int(value) if 1 <= value <= MAX_TOTAL_STEPS and value == int(value) else None
