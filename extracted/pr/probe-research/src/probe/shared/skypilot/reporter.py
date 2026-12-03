"""The setup line that installs a host-mode probe-node on a SkyPilot VM, so its GPUs keep reporting after the job
ends (A15). Kubernetes and SSH pools (k3s) have the DaemonSet instead; a container-only machine skips it at run time."""

from __future__ import annotations

import shlex
from collections.abc import Iterable

#: In the line itself, so a task that already has it (a recovery, a re-launch) never gets it twice.
MARKER = "# probe-node reporter (Probe's SkyPilot policy)"
#: The secret the line reads its enrollment token from.
ENROLL_SECRET = "PROBE_ENROLL_TOKEN"
NODE_SCRIPT_URL = "https://github.com/prbe-ai/probe/releases/download/probe-node-latest/node.sh"
#: SkyPilot infra names whose machines run the probe-node DaemonSet, not a host install.
_CLUSTER_INFRA = frozenset({"kubernetes", "ssh"})


def needs_reporter(clouds: Iterable[str | None]) -> bool:
    """A VM cloud, or one the optimizer has yet to pick: the line itself skips Kubernetes and non-systemd hosts."""
    return any(cloud not in _CLUSTER_INFRA for cloud in clouds)


def build_setup(
    setup: str | None, base_url: str | None, *, should_report_activity: bool = True
) -> str | None:
    """`setup` with the reporter line first, or None when it already has one. Never fails the setup: a probe-node
    that does not install says so on stderr and the job goes on. Without activity, `PROBE_NODE_ACTIVITY=0` goes
    to node.sh, and `probe-node install` writes it into the unit."""
    if setup is not None and MARKER in setup:
        return None
    env = f'{ENROLL_SECRET}="${ENROLL_SECRET}"'
    if base_url:
        env += f" PROBE_BASE_URL={shlex.quote(base_url)}"
    if not should_report_activity:
        env += " PROBE_NODE_ACTIVITY=0"
    line = (
        f"{MARKER}\n"
        'if [ -z "${KUBERNETES_SERVICE_HOST:-}" ] && [ -d /run/systemd/system ] '
        "&& ! systemctl is-active --quiet probe-node 2>/dev/null; then\n"
        f"  (curl -fsSL {NODE_SCRIPT_URL} | sudo -n env {env} sh) "
        "|| echo 'probe: probe-node did not install; the job runs without it' >&2\n"
        "fi\n"
    )
    return line + (setup or "")
