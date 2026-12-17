"""Committed external work and its correlation back to Harness Core."""

from typing import TYPE_CHECKING

from ..._lazy_exports import submodules_on_first_access as _submodules_on_first_access
from .execution import PendingLLMActionExecutor, execute_pending_action
from .executor import ActionExecutor, ActionLiveOutputPublisher
from .models import ActionExecutionResult

__all__ = [
    "ActionExecutionResult",
    "ActionExecutor",
    "ActionLiveOutputPublisher",
    "PendingLLMActionExecutor",
    "execute_pending_action",
]

# A module `__getattr__` makes type checkers accept any imported name, so they do not see it.
if not TYPE_CHECKING:
    __getattr__ = _submodules_on_first_access(__name__)
    del TYPE_CHECKING, _submodules_on_first_access
