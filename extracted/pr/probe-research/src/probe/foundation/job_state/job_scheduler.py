"""The interface each scheduler variant (`job_schedulers/`) gives `job_state`."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, ClassVar, Protocol

if TYPE_CHECKING:
    from .job_state import JobInstance, JobVerdict


class JobScheduler(Protocol):
    #: The `JobInstance.scheduler` it answers for.
    kind: ClassVar[str]

    def read_current(self, environ: Mapping[str, str]) -> "JobInstance | None":
        """The instance a process with ``environ`` runs in, from the variables alone; None outside one."""
        ...

    def read_states(self, instances: "list[JobInstance]") -> "dict[JobInstance, JobVerdict]":
        """What this scheduler, asked from this machine, says of each. Blocking. An instance left out is UNKNOWN."""
        ...
