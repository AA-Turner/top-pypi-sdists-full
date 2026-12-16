"""Identity: which machine, which job, which process this is (audit 12-13 D1, one owner)."""

from __future__ import annotations

from dataclasses import dataclass

from probe.foundation.identity.environment import Environment, get_environment
from probe.foundation.identity.machine import MachineIdentity, get_machine
from probe.foundation.identity.process import ProcessIdentity


@dataclass(frozen=True)
class Identity:
    machine: MachineIdentity
    environment: Environment
    process: ProcessIdentity

    @property
    def job_name(self) -> str:
        """`slurm-<job>-<node>` or `pod-<name>`; "" outside a job."""
        return self.environment.job_name


def get_identity() -> Identity:
    """This process's identity, read now (cheap: a few small files)."""
    return Identity(get_machine(), get_environment(), ProcessIdentity.get_current())
