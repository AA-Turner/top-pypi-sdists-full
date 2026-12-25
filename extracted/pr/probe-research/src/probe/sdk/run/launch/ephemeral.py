"""Does a file's storage outlive the job that wrote it? Decides whether output capture may record an un-uploadable file as a pointer or must refuse it (a throwaway disk). Details: DESIGN.md."""

from __future__ import annotations

import os
from collections.abc import Mapping

ENV = "PROBE_EPHEMERAL"

THROWAWAY_FSTYPES = frozenset({
    "overlay", "overlayfs", "aufs", "tmpfs", "ramfs", "devtmpfs", "squashfs", "zram",
    # Rootless containers (Podman) and unprivileged images mount their layers
    # through FUSE: a container's own disk all the same.
    "fuse.fuse-overlayfs", "fuse.squashfuse", "fuse.squashfuse_ll", "squashfuse",
})
#: Kernel views, not storage. A walk never enters them: with the working folder
#: at `/`, `/proc/<pid>/environ` is a "new file" holding every secret in the
#: environment.
PSEUDO_FSTYPES = frozenset({
    "proc", "sysfs", "devtmpfs", "devpts", "cgroup", "cgroup2", "mqueue", "debugfs", "tracefs",
    "securityfs", "pstore", "bpf", "fusectl", "configfs", "binfmt_misc", "hugetlbfs", "autofs",
    "nsfs", "rpc_pipefs", "efivarfs", "selinuxfs",
})
#: FUSE filesystems that are local, not remote storage.
LOCAL_FUSE_FSTYPES = frozenset({
    "fuse.lxcfs", "fuse.gvfsd-fuse", "fuse.portal", "fuse.snapfuse", "fuse.xdg-document-portal",
    "fuse.appimagekit", "fuseblk",
})
#: Environment variables that mean "this machine is disposable".
MACHINE_MARKERS = (
    "MODAL_TASK_ID", "KUBERNETES_SERVICE_HOST", "COLAB_RELEASE_TAG", "TRAINING_JOB_NAME",
    "SM_TRAINING_ENV", "AWS_BATCH_JOB_ID", "SKYPILOT_TASK_ID", "RUNPOD_POD_ID",
    "GITHUB_ACTIONS", "GITLAB_CI", "BUILDKITE", "SLURM_JOB_ID",
)
_MODAL_VOLUMES = "/__modal/volumes"
_realpath = os.path.realpath  # indirection so tests can map links without patching os


_projected: list = [None, ()]  # [the table it came from, its (point, fstype) pairs]


def _mounts() -> tuple[tuple[str, str], ...]:
    """((mount point, fstype), ...) from the one mount table (`filesystems.get_mounts`), longest first;
    of two mounts on one point, the one on top first."""
    from probe.foundation.os_backend import filesystems

    table = filesystems.get_mounts()
    if _projected[0] is not table:  # a per-file sweep asks once per file
        _projected[:] = [table, tuple((mount.point, mount.fstype) for mount in table)]
    return _projected[1]


def mount_points() -> frozenset[str]:
    """Every mount point, directories and single bind-mounted files alike."""
    return frozenset(point for point, _fstype in _mounts())


def pseudo_mountpoints() -> frozenset[str]:
    """Mount points of kernel pseudo-filesystems (`/proc`, `/sys` ...)."""
    return frozenset(point for point, fstype in _mounts() if fstype in PSEUDO_FSTYPES)


def refresh() -> None:
    """Forget the cached mount table (a mount appeared or went)."""
    from probe.foundation.os_backend import filesystems

    filesystems.refresh()


def fstype_of(path: str) -> str | None:
    """The filesystem type holding `path`'s real location, or None when the
    platform has no mount table (macOS, Windows)."""
    return _fstype_at(_realpath(path))


def _fstype_at(real: str) -> str | None:
    for mountpoint, fstype in _mounts():
        if mountpoint == "/" or real == mountpoint or real.startswith(mountpoint.rstrip("/") + "/"):
            return fstype
    return None


def has_machine_marker(env: Mapping[str, str] | None = None) -> bool:
    """A scheduler or cloud started this process (``env``, else the process's own): a pod, a batch job, a CI job."""
    env = os.environ if env is None else env
    return any(env.get(name) for name in MACHINE_MARKERS)


def machine_is_disposable() -> bool:
    if has_machine_marker():
        return True
    if (os.environ.get("CI") or "").strip().lower() in {"1", "true", "yes"}:
        return True
    from probe.foundation.identity import get_environment

    return get_environment().is_container


def storage_is_durable(path: str) -> bool:
    """True when the storage holding `path` outlives this job."""
    return describe(path)["durable"]


def describe(path: str) -> dict:
    """``{"durable": bool, "fstype": str|None, "reason": str}`` for `path`."""
    override = (os.environ.get(ENV) or "").strip().lower()
    if override in {"1", "true", "yes", "on"}:
        return {"durable": False, "fstype": None, "reason": f"{ENV}=1"}
    if override in {"0", "false", "no", "off"}:
        return {"durable": True, "fstype": None, "reason": f"{ENV}=0"}
    real = _realpath(path)
    fstype = _fstype_at(real)
    if fstype in THROWAWAY_FSTYPES:
        return {"durable": False, "fstype": fstype, "reason": "throwaway filesystem"}
    if fstype == "9p" and os.environ.get("MODAL_TASK_ID"):
        inside = real == _MODAL_VOLUMES or real.startswith(_MODAL_VOLUMES + "/")
        return {
            "durable": inside,
            "fstype": fstype,
            "reason": "Modal Volume" if inside else "Modal internal mount",
        }
    from probe.foundation.os_backend.filesystems import NETWORK_FSTYPES

    if fstype in NETWORK_FSTYPES or (
        fstype is not None and fstype.startswith("fuse.") and fstype not in LOCAL_FUSE_FSTYPES
    ):
        return {"durable": True, "fstype": fstype, "reason": "network or shared filesystem"}
    disposable = machine_is_disposable()
    return {
        "durable": not disposable,
        "fstype": fstype,
        "reason": "local disk on a disposable machine" if disposable else "local disk",
    }
