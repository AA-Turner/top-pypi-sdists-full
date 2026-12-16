"""Slurm: a job instance from `SLURM_*` variables, and whether it ended from this machine's `scontrol`, `squeue` and
`sacct` (the person's own Slurm rights). Only a definite answer ends an instance; anything else is UNKNOWN."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time
from collections.abc import Callable, Mapping
from typing import ClassVar

from ..job_state import JobInstance, JobState, JobVerdict

#: Each command's time limit: a slurmctld that does not answer is UNKNOWN, never a guess.
TIMEOUT_SECONDS = 15.0
#: How long this machine's cluster name (`scontrol show config`) is kept.
_CLUSTER_KEEP_SECONDS = 600.0
#: States in which the instance's processes may still run, or it is requeued and not yet back in line: alive
#: whatever its restart count says (`job_state_string`: a flag wins over the base state).
HELD_STATES = frozenset({"COMPLETING", "REQUEUED", "REQUEUE_FED", "REQUEUE_HOLD", "SPECIAL_EXIT", "SIGNALING",
                         "STAGE_OUT", "RESIZING"})
#: States of a job still in line or running: this instance is alive unless the job restarted since.
LIVE_STATES = frozenset({"PENDING", "RUNNING", "SUSPENDED", "CONFIGURING", "STOPPED", "RESV_DEL_HOLD",
                         "POWER_UP_NODE", "UPDATE_DB"})
#: States of a job that is over.
TERMINAL_STATES = frozenset({"BOOT_FAIL", "CANCELLED", "COMPLETED", "DEADLINE", "FAILED", "NODE_FAIL",
                             "OUT_OF_MEMORY", "PREEMPTED", "TIMEOUT", "REVOKED"})
#: `sacct` on a cluster that keeps no accounting: only `squeue` knows its jobs.
NO_ACCOUNTING = "accounting storage is disabled"

Run = Callable[[list[str]], "subprocess.CompletedProcess[str]"]


def read_cluster_name(text: str) -> str:
    """`scontrol show config`'s `ClusterName = <name>`."""
    for line in text.splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "ClusterName":
            return value.strip()
    return ""


def _run(argv: list[str]) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(argv, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=False,
                          stdin=subprocess.DEVNULL)


class SlurmJobs:
    kind: ClassVar[str] = "slurm"

    def __init__(self, run: Run = _run) -> None:
        self._run = run
        #: (cluster name or None when unread, why, when read).
        self._cluster: tuple[str | None, str, float] | None = None

    def read_current(self, environ: Mapping[str, str]) -> JobInstance | None:
        job, cluster = environ.get("SLURM_JOB_ID") or "", environ.get("SLURM_CLUSTER_NAME") or ""
        if not job.strip() or not cluster.strip():
            return None
        try:
            restart = int(environ.get("SLURM_RESTART_COUNT") or 0)
        except ValueError:
            return None
        node = environ.get("SLURMD_NODENAME") or socket.gethostname()
        return JobInstance(self.kind, cluster.strip(), job.strip(), max(restart, 0), node)

    def read_states(self, instances: list[JobInstance]) -> dict[JobInstance, JobVerdict]:
        cluster, why = self._read_cluster()
        if cluster is None:
            return {one: JobVerdict(JobState.UNKNOWN, why) for one in instances}
        verdicts = {one: JobVerdict(JobState.UNKNOWN, f"Slurm here is cluster {cluster}, the job ran on {one.cluster}")
                    for one in instances if one.cluster.lower() != cluster.lower()}
        asked = [one for one in instances if one not in verdicts]
        if not asked:
            return verdicts
        rows, why = self._read_queue()
        if rows is None:
            return {**verdicts, **{one: JobVerdict(JobState.UNKNOWN, why) for one in asked}}
        gone = []
        for one in asked:
            row = rows.get(one.job_id)
            if row is None:
                gone.append(one)
            else:
                verdicts[one] = _get_queued_verdict(one, *row)
        if gone:
            verdicts.update(self._read_accounting(gone))
        return verdicts

    def _read_cluster(self) -> tuple[str | None, str]:
        if self._cluster is not None and time.monotonic() - self._cluster[2] < _CLUSTER_KEEP_SECONDS:
            return self._cluster[0], self._cluster[1]
        done, why = self._ask(["scontrol", "show", "config"])
        name = read_cluster_name(done.stdout) if done is not None else ""
        found = (name or None, why if done is None else ("Slurm here names no cluster" if not name else ""))
        self._cluster = (*found, time.monotonic())
        return found

    def _read_queue(self) -> tuple[dict[str, tuple[str, int]] | None, str]:
        """This user's jobs Slurm still holds, finished ones too: job id -> (state, restart count)."""
        import pwd

        try:
            user = pwd.getpwuid(os.getuid()).pw_name
        except (KeyError, AttributeError):
            return None, "this machine has no name for this user"
        done, why = self._ask(["squeue", "-h", "-a", "-t", "all", "-u", user,
                               "-O", "JobID:40,State:30,RestartCnt:12"])
        if done is None:
            return None, why
        rows: dict[str, tuple[str, int]] = {}
        for line in done.stdout.splitlines():
            parts = line.split()
            if not parts:
                continue
            try:
                if len(parts) != 3:
                    raise ValueError(line)
                rows[parts[0]] = (parts[1].upper(), int(parts[2]))
            except ValueError:
                # Never skipped: a job missing from an answer Probe cannot read is not a job that ended (Codex).
                return None, f"squeue gave a line Probe cannot read ({line.strip()[:80]})"
        return rows, ""

    def _read_accounting(self, instances: list[JobInstance]) -> dict[JobInstance, JobVerdict]:
        """Jobs `squeue` no longer holds: ended once `sacct` says so, or keeps no record of them."""
        ids = ",".join(dict.fromkeys(one.job_id for one in instances))
        done, why = self._ask(["sacct", "-n", "-X", "-P", "-j", ids, "-o", "JobIDRaw,State"],
                              is_refusal_ok=lambda text: NO_ACCOUNTING in text.lower())
        if done is None:
            return {one: JobVerdict(JobState.UNKNOWN, why) for one in instances}
        states = {}
        if done.returncode == 0:
            for line in done.stdout.splitlines():
                if not line.strip():
                    continue
                raw, _, state = line.partition("|")
                if not raw.strip() or not state.strip():
                    why = f"sacct gave a line Probe cannot read ({line.strip()[:80]})"
                    return {one: JobVerdict(JobState.UNKNOWN, why) for one in instances}
                states[raw.strip()] = state.split()[0].upper()
        verdicts = {}
        for one in instances:
            state = states.get(one.job_id)
            if state is None:
                verdicts[one] = JobVerdict(JobState.ENDED, "Slurm no longer lists it and keeps no record of it")
            elif state in TERMINAL_STATES:
                verdicts[one] = JobVerdict(JobState.ENDED, f"Slurm's record says {state}")
            else:
                verdicts[one] = JobVerdict(JobState.UNKNOWN, f"squeue no longer lists it but sacct says {state}")
        return verdicts

    def _ask(self, argv: list[str], *, is_refusal_ok: Callable[[str], bool] | None = None):
        """``argv``'s finished process, or (None, why) when it cannot run, times out or fails."""
        if shutil.which(argv[0]) is None:
            return None, f"this machine has no `{argv[0]}` (Slurm's commands)"
        try:
            done = self._run(argv)
        except subprocess.TimeoutExpired:
            return None, f"`{argv[0]}` did not answer in {int(TIMEOUT_SECONDS)} s"
        except OSError as error:
            return None, f"`{argv[0]}` could not run ({error.strerror or type(error).__name__})"
        if done.returncode != 0 and not (is_refusal_ok and is_refusal_ok(done.stderr + done.stdout)):
            last = (done.stderr.strip().splitlines() or ["no message"])[-1][:120]
            return None, f"`{argv[0]}` failed ({last})"
        return done, ""


def _get_queued_verdict(instance: JobInstance, state: str, restarts: int) -> JobVerdict:
    """A job Slurm still holds in ``state``, restarted ``restarts`` times so far."""
    base = state.rstrip("+*")
    if base in HELD_STATES:
        return JobVerdict(JobState.ALIVE, f"Slurm says {base}")
    if restarts > instance.restart:
        return JobVerdict(JobState.ENDED, f"the job restarted ({restarts} restarts): this run of it ended")
    if restarts < instance.restart:
        return JobVerdict(JobState.UNKNOWN, f"Slurm counts {restarts} restarts, fewer than this run's {instance.restart}")
    if base in TERMINAL_STATES:
        return JobVerdict(JobState.ENDED, f"Slurm says {base}")
    if base in LIVE_STATES:
        return JobVerdict(JobState.ALIVE, f"Slurm says {base}")
    return JobVerdict(JobState.UNKNOWN, f"Slurm says {base}, which Probe does not read")
