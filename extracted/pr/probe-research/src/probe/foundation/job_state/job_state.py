"""Has this scheduler job ended? A job instance as its scheduler names it (`JobInstance`), what the scheduler says of
it now (`JobVerdict`), and the registry that picks the scheduler (Slurm now; Kubernetes can follow). Why: DESIGN.md."""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from probe.foundation.compat.compat import StrEnum


class JobState(StrEnum):
    """What a scheduler says of one job instance. UNKNOWN is never a guess either way: the caller waits."""

    ALIVE = "alive"
    ENDED = "ended"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class JobInstance:
    """One run of one job: its scheduler, cluster, job id, restart count (a requeued job runs again under the same
    id) and the node it ran on."""

    scheduler: str
    cluster: str
    job_id: str
    restart: int = 0
    node: str = ""

    def to_record(self) -> dict:
        return {"scheduler": self.scheduler, "cluster": self.cluster, "job_id": self.job_id,
                "restart": self.restart, "node": self.node}

    @classmethod
    def from_record(cls, record: object) -> "JobInstance | None":
        """The instance a record (`to_record`) names, or None when it is not one."""
        if not isinstance(record, Mapping):
            return None
        values = [record.get(name) for name in ("scheduler", "cluster", "job_id")]
        restart, node = record.get("restart", 0), record.get("node", "")
        if not all(isinstance(value, str) and value for value in values):
            return None
        if not isinstance(restart, int) or isinstance(restart, bool) or restart < 0 or not isinstance(node, str):
            return None
        return cls(values[0], values[1], values[2], restart, node)

    def describe(self) -> str:
        """`Slurm job 42 (restart 0) on cluster smoke`."""
        return f"{self.scheduler.capitalize()} job {self.job_id} (restart {self.restart}) on cluster {self.cluster}"


@dataclass(frozen=True)
class JobVerdict:
    state: JobState
    #: Why, in a few plain words, for `probe outbox status` and the service's log.
    why: str


def get_current_job(environ: Mapping[str, str] | None = None) -> JobInstance | None:
    """The scheduler job instance this process runs in, from its variables alone (no command runs), or None outside
    one a scheduler here can later say has ended."""
    env = os.environ if environ is None else environ
    for scheduler in _get_schedulers().values():
        found = scheduler.read_current(env)
        if found is not None:
            return found
    return None


def read_job_states(instances: Iterable[JobInstance]) -> dict[JobInstance, JobVerdict]:
    """What each instance's scheduler, asked from this machine, says of it now. Blocking (commands with their own
    time limits): a thread. Never raises: a failed ask is UNKNOWN."""
    by_kind: dict[str, list[JobInstance]] = {}
    for instance in dict.fromkeys(instances):
        by_kind.setdefault(instance.scheduler, []).append(instance)
    verdicts: dict[JobInstance, JobVerdict] = {}
    schedulers = _get_schedulers()
    for kind, group in by_kind.items():
        scheduler = schedulers.get(kind)
        if scheduler is None:
            verdicts.update((one, JobVerdict(JobState.UNKNOWN, f"Probe cannot ask a {kind} scheduler")) for one in group)
            continue
        try:
            found = scheduler.read_states(group)
        except Exception as error:  # noqa: BLE001 -- an ask that failed says nothing either way
            found = {}
            why = f"asking {kind} failed ({type(error).__name__})"
        else:
            why = f"{kind} gave no answer"
        verdicts.update((one, found.get(one) or JobVerdict(JobState.UNKNOWN, why)) for one in group)
    return verdicts


def _get_schedulers() -> dict:
    """The registry: each scheduler kind's variant (`job_scheduler.JobScheduler`), made once."""
    if not _SCHEDULERS:
        from .job_schedulers.slurm import SlurmJobs

        _SCHEDULERS.update({SlurmJobs.kind: SlurmJobs()})
    return _SCHEDULERS


_SCHEDULERS: dict = {}
