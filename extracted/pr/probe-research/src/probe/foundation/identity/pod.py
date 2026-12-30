"""Am I in a Kubernetes pod, and which one: the one owner of that rule. Proof is what the kubelet itself leaves (the
pod's UID in the cgroup path or on the kubelet's mounts, its header in `/etc/hosts`) or the variable it sets, which an
ssh login or `env -i` drops. Never a host name's shape, never `NODE_NAME`. Bounded local reads. Why: DESIGN.md."""

from __future__ import annotations

import functools
import os
import re
import socket
import stat
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from probe.generated.units import BYTES_PER_KIB, BYTES_PER_MIB

SERVICE_HOST_ENV = "KUBERNETES_SERVICE_HOST"
#: Kubernetes' own limits (a DNS label, a DNS subdomain): a longer value is not a pod's and is left out, as the
#: server refuses a beat whose field is longer.
MAX_NAMESPACE_CHARS = 63
MAX_POD_NAME_CHARS = 253

#: The namespace file every service-account mount holds (no file: no token is mounted).
_NAMESPACE_FILE = "var/run/secrets/kubernetes.io/serviceaccount/namespace"
#: The pod UID in a cgroup path, dashed (cgroupfs) or underscored (systemd slice names cannot hold dashes).
_CGROUP_POD = re.compile(r"pod([0-9a-f]{8}[-_][0-9a-f]{4}[-_][0-9a-f]{4}[-_][0-9a-f]{4}[-_][0-9a-f]{12})")
#: A kubelet pod directory on a mount's source path (`/var/lib/kubelet/pods/<uid>/etc-hosts`).
_KUBELET_POD_DIR = re.compile(r"(?:^|/)pods/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/")
#: The files the kubelet mounts from the pod's own directory into every container.
_KUBELET_FILES = ("/etc/hosts", "/dev/termination-log", "/etc/hostname")
#: The first line of a hosts file the kubelet writes; the second when the pod shares its node's network.
_HOSTS_HEADER = "# Kubernetes-managed hosts file."
_HOST_NETWORK_HEADER = "# Kubernetes-managed hosts file (host network)."
_ALIASES_HEADER = "# Entries added by HostAliases."
#: The addresses the kubelet lists before the pod's own.
_FIXED_ADDRESSES = ("127.", "::1", "fe00::")
#: A mount table can hold thousands of lines on a shared machine; every other file here is far under its limit.
_MAX_MOUNTINFO_BYTES = 2 * BYTES_PER_MIB
_MAX_FILE_BYTES = 64 * BYTES_PER_KIB


@dataclass(frozen=True)
class KubeletFacts:
    """What the kubelet left in this container's files; all empty outside a pod."""

    uid: str | None = None
    has_hosts_header: bool = False
    #: The pod shares its node's network, so the host name is the node's.
    is_host_network: bool = False
    #: The pod's host name as the kubelet wrote it in the hosts file, on the pod's own network only.
    hostname: str | None = None
    namespace: str | None = None

    @property
    def is_pod(self) -> bool:
        return self.uid is not None or self.has_hosts_header


@dataclass(frozen=True)
class Pod:
    """The pod this process runs in; each field None when it cannot be known."""

    uid: str | None
    namespace: str | None
    name: str | None


@functools.cache
def read_kubelet_facts(root: Path | str = "/") -> KubeletFacts:
    """The kubelet's files under `root`, once per process (they do not change under it). Linux containers only:
    nothing is opened on macOS or Windows."""
    if root == "/" and not sys.platform.startswith("linux"):
        return KubeletFacts()
    base = Path(root)
    hosts = read_head(base / "etc" / "hosts").splitlines()
    is_host_network = _HOST_NETWORK_HEADER in hosts
    has_header = is_host_network or _HOSTS_HEADER in hosts
    uid = find_cgroup_pod_uid(read_head(base / "proc" / "self" / "cgroup"))
    if uid is None:
        # cgroup v2 with its own cgroup namespace (containerd's and CRI-O's default) shows `0::/`: no pod in it.
        uid = _find_kubelet_pod_uid(read_head(base / "proc" / "self" / "mountinfo", _MAX_MOUNTINFO_BYTES))
    return KubeletFacts(
        uid=uid,
        has_hosts_header=has_header,
        is_host_network=is_host_network,
        hostname=_find_pod_hostname(hosts) if has_header and not is_host_network else None,
        namespace=read_head(base / _NAMESPACE_FILE).strip() or None,
    )


def is_in_pod(environ: Mapping[str, str], facts: KubeletFacts) -> bool:
    return facts.is_pod or bool((environ.get(SERVICE_HOST_ENV) or "").strip())


def read_pod(environ: Mapping[str, str] | None = None, root: Path | str = "/") -> Pod | None:
    """The pod a process with `environ` (default: this one's) runs in, None outside one."""
    env = os.environ if environ is None else environ
    facts = read_kubelet_facts(root)
    if not is_in_pod(env, facts):
        return None
    namespace = (env.get("POD_NAMESPACE") or "").strip() or facts.namespace
    name = (env.get("POD_NAME") or "").strip() or facts.hostname or _get_own_hostname(env, facts)
    return Pod(
        uid=facts.uid,
        namespace=_keep_name(namespace, MAX_NAMESPACE_CHARS),
        name=_keep_name(name, MAX_POD_NAME_CHARS),
    )


def _keep_name(value: str | None, limit: int) -> str | None:
    """`value` where Kubernetes could have made it, else None: one NUL from a damaged file would refuse every beat."""
    return value if value and len(value) <= limit and value.isascii() and value.isprintable() else None


def find_cgroup_pod_uid(cgroup: str) -> str | None:
    """The pod UID on a cgroup path (or the first in a cgroup file), underscores turned back into dashes."""
    for line in cgroup.splitlines():
        if "kubepods" in line and (match := _CGROUP_POD.search(line)):
            return match.group(1).replace("_", "-")
    return None


def _find_kubelet_pod_uid(mountinfo: str) -> str | None:
    """The pod UID in the source path of a file the kubelet mounts from the pod's directory (mountinfo's 4th
    field is the mount's root, its 5th where it is mounted), else None."""
    for line in mountinfo.splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) > 4 and fields[4] in _KUBELET_FILES and (match := _KUBELET_POD_DIR.search(fields[3])):
            return match.group(1)
    return None


def _find_pod_hostname(hosts: list[str]) -> str | None:
    """The host name on the kubelet's line for the pod's own address: `<ip> [<fqdn>] <hostname>`, the first under its
    header past the fixed ones, and above its aliases."""
    for line in hosts[hosts.index(_HOSTS_HEADER) + 1 :]:
        if line == _ALIASES_HEADER:
            return None
        fields = line.split()
        if len(fields) > 1 and not line.startswith("#") and not fields[0].startswith(_FIXED_ADDRESSES):
            return fields[-1]
    return None


def _get_own_hostname(env: Mapping[str, str], facts: KubeletFacts) -> str | None:
    """The host name of a pod whose hosts file is not the kubelet's, only where the kubelet's variable shows this is
    the pod's own container (a container started inside a pod has the pod's cgroup and a name of its own). On the
    node's network it is the node's, so None: two jobs of one node are not one pod."""
    if facts.is_host_network or not (env.get(SERVICE_HOST_ENV) or "").strip():
        return None
    name = (env.get("HOSTNAME") or "").strip()
    if not name:
        try:
            name = socket.gethostname().strip()
        except OSError:
            return None
    return name if name != (env.get("NODE_NAME") or "").strip() else None


def read_head(path: Path, limit: int = _MAX_FILE_BYTES) -> str:
    """At most `limit` bytes of a regular file as text; "" when it cannot be read. Never waits on a FIFO."""
    try:
        with open(path, "rb", opener=_open_without_waiting) as file:
            if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
                return ""
            return file.read(limit).decode("utf-8", errors="replace")
    except (OSError, ValueError):
        return ""


def _open_without_waiting(path: str, flags: int) -> int:
    return os.open(path, flags | getattr(os, "O_NONBLOCK", 0))
