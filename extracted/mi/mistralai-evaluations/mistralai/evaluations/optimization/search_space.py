"""Search space declaration for prompt/harness optimization.

A candidate is a set of *values* injected into a task via ``System.params``. Since
``System.params`` is strictly scalar-typed (``str | int | float | bool``), the search
space cannot be smuggled through a validated ``System``. Instead the user declares a
plain ``params`` dict whose optimizable slots are wrapped in :class:`Tunable`; the runtime
extracts the tunables, evolves them, and compiles concrete ``System`` objects per
candidate.

    params = {
        "system_prompt": Tunable("You are a helpful assistant."),
        "snippet_limit": Tunable(600, bounds=(200, 2000)),
        "temperature":   0.1,   # fixed — not a Tunable, never evolved
    }
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Annotated, Any

from pydantic import BaseModel, StringConstraints

# Mirrors the value type accepted by ``System.params``.
type Scalar = str | int | float | bool


@dataclass(frozen=True)
class Tunable:
    """A single optimizable slot in the search space, seeded with ``seed``.

    ``bounds`` constrains numeric slots (the mutator's proposals are clamped to the range).
    The mutator infers what a slot means from its name, value, and type.
    """

    seed: Scalar
    bounds: tuple[float, float] | None = field(default=None, kw_only=True)  # numeric slots only


class TunableSystem(BaseModel):
    """A ``System`` *template* for ``evaluation.optimize()``: shaped like ``System`` (a ``name``
    plus ``params``), but its params may hold :class:`Tunable` slots to declare the search space.

    ``System`` itself stays strictly scalar — the optimizer extracts the tunables and
    materializes concrete scalar ``System`` objects per candidate, so a ``Tunable`` never
    reaches the task/scorers (and ``System``'s public type is unchanged)."""

    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    params: dict[str, str | int | float | bool | Tunable]


def extract(params: Mapping[str, Any]) -> tuple[dict[str, Scalar], dict[str, Tunable]]:
    """Split a params template into (fixed scalars, tunable slots)."""
    fixed: dict[str, Scalar] = {}
    tunables: dict[str, Tunable] = {}
    for key, value in params.items():
        if isinstance(value, Tunable):
            tunables[key] = value
        else:
            fixed[key] = value
    return fixed, tunables


def seed_values(tunables: Mapping[str, Tunable]) -> dict[str, Scalar]:
    """The initial candidate: every tunable at its seed."""
    return {key: t.seed for key, t in tunables.items()}


def materialize(fixed: Mapping[str, Scalar], overrides: Mapping[str, Scalar]) -> dict[str, Scalar]:
    """Compile a concrete ``System.params`` dict from fixed slots + evolved overrides."""
    return {**fixed, **overrides}


# JSON/LLM string spellings that must coerce to False — plain ``bool("false")`` is True.
_FALSEY_STRINGS = {"", "false", "0", "no", "off", "none", "null"}


def _coerce_to_bool(value: Any) -> bool:
    """Coerce a mutator's proposed value to bool. Any non-empty string is truthy in Python,
    so a JSON boolean delivered as ``"false"``/``"0"``/``"no"`` would silently flip the slot;
    handle those spellings explicitly."""
    if isinstance(value, str):
        return value.strip().lower() not in _FALSEY_STRINGS
    return bool(value)


def _coerce_to_float(value: Any) -> float:
    """Coerce to a finite float: ``float("nan")`` and ``float("inf")`` parse fine, but a NaN or
    infinite value would poison the candidate's params (and clamping would silently turn it into a bound)."""
    number = float(value)
    if not math.isfinite(number):
        msg = "not a finite number"
        raise ValueError(msg)
    return number


def _coerce_to_int(value: Any) -> int:
    """Coerce to int, routing through float first: ``int("600.0")`` raises, but the mutator's
    JSON often delivers integers as decimal strings/floats, so parse them rather than crash."""
    return int(_coerce_to_float(value))


def coerce(tunable_slot: Tunable, value: Any) -> Scalar:
    """Coerce a proposed value back to the slot's seed type and clamp to bounds.

    The reflective mutator returns JSON, so a numeric slot may come back as the wrong
    numeric type or out of range; keep the candidate valid rather than trusting the LLM.
    Raises ``ValueError`` when a numeric slot is proposed a non-finite value (NaN or
    +/-infinity) or an unparsable one; the caller keeps the parent value for that slot.
    """
    seed = tunable_slot.seed
    if value is None:  # a JSON null is not a usable value — fall back to the seed
        return seed
    result: Scalar
    if isinstance(seed, bool):
        result = _coerce_to_bool(value)
    elif isinstance(seed, int):
        result = _coerce_to_int(value)
    elif isinstance(seed, float):
        result = _coerce_to_float(value)
    else:
        result = str(value)

    if tunable_slot.bounds is not None and isinstance(result, int | float) and not isinstance(result, bool):
        lo, hi = tunable_slot.bounds
        clamped = max(lo, min(hi, float(result)))
        result = int(clamped) if isinstance(seed, int) else clamped
    return result
