"""Synthetic ``call:`` return cursor shared by the executor and cancel-above.

Callers always park on ``<call_id>::after_call`` while the callee runs. After
return, the virtual route advances to the authored ``next`` (or ``END``).
Parking on the authored ``next`` id itself would look identical to executing
that step after a finished call.
"""

from __future__ import annotations

from typing import Callable, Optional

from rasa.mantle.skills.steps import BaseStep, CallStep, EndStep, RouteStep
from rasa.shared.core.flows.steps.constants import END_STEP

CALL_RETURN_SUFFIX = "::after_call"


def call_return_step_id(call_step_id: str) -> str:
    """Return the synthetic cursor id for a call step's return."""
    return f"{call_step_id}{CALL_RETURN_SUFFIX}"


def call_return_cursor(step: CallStep) -> str:
    """Return the step id the caller parks on while the callee runs."""
    return call_return_step_id(step.id)


def virtual_catalog_step(
    step_by_id: Callable[[str], Optional[BaseStep]],
    step_id: str,
) -> Optional[BaseStep]:
    """Return a synthetic step for a cursor that is not in the catalog.

    ``END`` is a virtual end step. ``<call_id>::after_call`` is a virtual
    route whose branches are the call's ``next`` (conditional list, string, or
    omitted→``END``), evaluated after the callee returns. The caller resolves
    an authored step first, so a real step with the same id wins.
    """
    if step_id == END_STEP:
        return EndStep()
    if not step_id.endswith(CALL_RETURN_SUFFIX):
        return None
    call_step = step_by_id(step_id.removesuffix(CALL_RETURN_SUFFIX))
    if not isinstance(call_step, CallStep):
        return None
    if isinstance(call_step.next, list):
        return RouteStep(id=step_id, next=call_step.next)
    return RouteStep(id=step_id, next=call_step.next or END_STEP)
