"""Union SDK - Proprietary extensions for Flyte.

This package provides Union-specific functionality on top of the open-source Flyte SDK.
"""

from flyteplugins.union._debug import debug, with_debugcontext
from flyteplugins.union._fork import ForkPlan, PlannedAction, fork, fork_plan, with_forkcontext

# `SSHDebug` lives in `flyteplugins.union.remote` — import it from there
# (`from flyteplugins.union.remote import SSHDebug`).
__all__ = [
    "ForkPlan",
    "PlannedAction",
    "debug",
    "fork",
    "fork_plan",
    "with_debugcontext",
    "with_forkcontext",
]
