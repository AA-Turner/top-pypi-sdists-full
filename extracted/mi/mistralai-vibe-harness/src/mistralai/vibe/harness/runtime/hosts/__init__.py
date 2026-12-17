"""Complete local and Workflow execution environments for the portable Runtime."""

from typing import TYPE_CHECKING

from .._lazy_exports import submodules_on_first_access as _submodules_on_first_access

__all__: list[str] = []

# A module `__getattr__` makes type checkers accept any imported name, so they do not see it.
if not TYPE_CHECKING:
    __getattr__ = _submodules_on_first_access(__name__)
    del TYPE_CHECKING, _submodules_on_first_access
