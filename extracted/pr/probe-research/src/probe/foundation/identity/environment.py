"""Where this process runs: in which container runtime, under which job scheduler, as which job.

The one answer to "am I in a container / a job" (audit 12-13 F4, D1). Reads only signals a
runtime or scheduler creates: a false positive costs a host its machine-id, a false negative
changes nothing from before.
"""

from __future__ import annotations

import functools
import os
import re
import socket
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.compat.compat import StrEnum


class ContainerRuntime(StrEnum):
    KUBERNETES = "kubernetes"
    PODMAN = "podman"
    DOCKER = "docker"
    CRIO = "cri-o"
    CONTAINERD = "containerd"
    LXC = "lxc"
    #: `$container` names one this list does not (systemd-nspawn, oci).
    OTHER = "other"


class Scheduler(StrEnum):
    SLURM = "slurm"
    KUBERNETES = "kubernetes"


class ContainerSignal(StrEnum):
    """What showed the container, as `launch` records it (`detected_via`)."""

    KUBERNETES = "kubernetes"
    CONTAINERENV = "containerenv"
    DOCKERENV = "dockerenv"
    ENV = "env"
    CGROUP = "cgroup"


#: (word in a cgroup path, the runtime it names), most specific first: a CRI-O or containerd
#: container of a pod is a pod's.
_CGROUP_RUNTIMES = (
    ("kubepods", ContainerRuntime.KUBERNETES),
    ("crio", ContainerRuntime.CRIO),
    ("libpod", ContainerRuntime.PODMAN),
    ("docker", ContainerRuntime.DOCKER),
    ("containerd", ContainerRuntime.CONTAINERD),
    ("lxc", ContainerRuntime.LXC),
)
#: `$container` (systemd's convention; podman sets it) → runtime.
_ENV_RUNTIMES = {"podman": ContainerRuntime.PODMAN, "docker": ContainerRuntime.DOCKER,
                 "lxc": ContainerRuntime.LXC, "lxc-libvirt": ContainerRuntime.LXC}
#: A Slurm job's cgroup (`/slurm/uid_1000/job_42/step_0`, cgroup v2's `/system.slice/slurmstepd.scope/job_42`).
_SLURM_CGROUP = re.compile(r"/slurm[^/]*/(?:uid_\d+/)?job_\d+|slurmstepd")


@dataclass(frozen=True)
class Environment:
    container: ContainerRuntime | None
    container_signal: ContainerSignal | None
    scheduler: Scheduler | None
    #: `slurm-<job id>-<node>` or `pod-<pod name>`, file-name safe; "" outside a job.
    job_name: str

    @property
    def is_container(self) -> bool:
        return self.container is not None

    @property
    def is_kubernetes(self) -> bool:
        return self.scheduler is Scheduler.KUBERNETES

    @property
    def is_in_job(self) -> bool:
        """Does the end of this job end every process in it: a container, a pod, a Slurm job?"""
        return self.container is not None or self.scheduler is not None


@dataclass(frozen=True)
class _FileFacts:
    has_dockerenv: bool
    has_containerenv: bool
    cgroups: str


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return ""


@functools.cache
def _read_file_facts(root: str) -> _FileFacts:
    """The files a runtime leaves, once per process (they do not change under it)."""
    base = Path(root)
    return _FileFacts(  # os.path.exists: False, never an error, where a sandbox denies the stat
        has_dockerenv=os.path.exists(base / ".dockerenv"),
        has_containerenv=os.path.exists(base / "run" / ".containerenv"),
        cgroups=_read(base / "proc" / "self" / "cgroup") + "\n" + _read(base / "proc" / "1" / "cgroup"),
    )


def _find_container(environ, facts: _FileFacts) -> tuple[ContainerRuntime | None, ContainerSignal | None]:
    if environ.get("KUBERNETES_SERVICE_HOST"):
        return ContainerRuntime.KUBERNETES, ContainerSignal.KUBERNETES
    if facts.has_containerenv:
        return ContainerRuntime.PODMAN, ContainerSignal.CONTAINERENV
    if facts.has_dockerenv:
        return ContainerRuntime.DOCKER, ContainerSignal.DOCKERENV
    named = (environ.get("container") or "").strip().lower()
    if named:
        return _ENV_RUNTIMES.get(named, ContainerRuntime.OTHER), ContainerSignal.ENV
    for word, runtime in _CGROUP_RUNTIMES:
        if word in facts.cgroups:
            return runtime, ContainerSignal.CGROUP
    return None, None


def _make_job_name(environ, scheduler: Scheduler | None) -> str:
    if scheduler is Scheduler.SLURM and environ.get("SLURM_JOB_ID"):
        name = f"slurm-{environ['SLURM_JOB_ID']}-{environ.get('SLURMD_NODENAME') or socket.gethostname()}"
    elif scheduler is Scheduler.KUBERNETES:
        name = f"pod-{environ.get('POD_NAME') or socket.gethostname()}"
    else:
        return ""
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)[:80]


def read_environment(environ=None, root: str = "/") -> Environment:
    """Where a process with `environ` (default: this one's) runs, from the files under `root`."""
    env = os.environ if environ is None else environ
    facts = _read_file_facts(root)
    container, signal = _find_container(env, facts)
    if env.get("SLURM_JOB_ID") or _SLURM_CGROUP.search(facts.cgroups):
        scheduler = Scheduler.SLURM
    elif env.get("KUBERNETES_SERVICE_HOST") or env.get("POD_NAME"):
        scheduler = Scheduler.KUBERNETES
    elif container is ContainerRuntime.KUBERNETES:
        scheduler = Scheduler.KUBERNETES
    else:
        scheduler = None
    return Environment(container, signal, scheduler, _make_job_name(env, scheduler))


def get_environment() -> Environment:
    """Where this process runs. Its variables are read each call (a test or a launcher sets them)."""
    return read_environment()
