"""What the policy writes into a task's commands: the setup line that installs a host-mode probe-node on a SkyPilot VM,
so its GPUs keep reporting after the job ends (A15; Kubernetes and SSH pools have the DaemonSet instead, a
container-only machine skips it at run time), and the link outcome echoed at the top of `run` (D7)."""

from __future__ import annotations

import os
import shlex
from collections.abc import Iterable

from probe.foundation.tls.server_ca import CA_BUNDLE_ENV

#: In the line itself, so a task that already has it (a recovery, a re-launch) never gets it twice.
MARKER = "# probe-node reporter (Probe's SkyPilot policy)"
#: The secret the line reads its enrollment token from.
ENROLL_SECRET = "PROBE_ENROLL_TOKEN"
#: The echo's marker: a re-applied policy (a retried request) replaces its line instead of adding another.
RUN_MARKER = "# probe link (Probe's SkyPilot policy)"
NODE_SCRIPT_URL = "https://github.com/prbe-ai/probe/releases/download/probe-node-latest/node.sh"
#: The cloud SkyPilot launched this VM on, lowercased (`aws`, `do`, `runpod`: the price catalog's provider names),
#: from the setup's `SKYPILOT_CLUSTER_INFO` JSON. probe-node sends it as the `provider` label, which the server
#: reads only when the machine could not tell its cloud itself, and then prices the VM by its GPUs.
_CLOUD_FROM_SKYPILOT = (
    "probe_cloud=$(printf '%s' \"${SKYPILOT_CLUSTER_INFO:-}\" "
    "| sed -n 's/.*\"cloud\": *\"\\([A-Za-z0-9_-]*\\)\".*/\\1/p' | tr '[:upper:]' '[:lower:]')"
)
#: SkyPilot infra names whose machines run the probe-node DaemonSet, not a host install.
_CLUSTER_INFRA = frozenset({"kubernetes", "ssh"})


def needs_reporter(clouds: Iterable[str | None]) -> bool:
    """A VM cloud, or one the optimizer has yet to pick: the line itself skips Kubernetes and non-systemd hosts."""
    return any(cloud not in _CLUSTER_INFRA for cloud in clouds)


def build_setup(
    setup: str | None,
    base_url: str | None,
    *,
    ca_value: str | None = None,
    should_report_activity: bool = True,
    is_spot: bool = False,
) -> str | None:
    """`setup` with the reporter line first, or None when it already has one. Never fails the setup: a probe-node
    that does not install says so on stderr and the job goes on. Without activity, `PROBE_NODE_ACTIVITY=0` goes
    to node.sh, and `probe-node install` writes it into the unit. The cloud SkyPilot chose goes along as the
    `provider` label, and `pricing=spot` when every resource asked for spot (OCI and Verda VMs cannot tell)."""
    if setup is not None and MARKER in setup:
        return None
    env = f'{ENROLL_SECRET}="${ENROLL_SECRET}"'
    if base_url:
        env += f" PROBE_BASE_URL={shlex.quote(base_url)}"
    if ca_value:
        env += f" {CA_BUNDLE_ENV}={shlex.quote(ca_value)}"
    if not should_report_activity:
        env += " PROBE_NODE_ACTIVITY=0"
    if is_spot:
        env += " PROBE_NODE_LABELS=pricing=spot${probe_cloud:+,provider=$probe_cloud}"
    else:
        env += " ${probe_cloud:+PROBE_NODE_LABELS=provider=$probe_cloud}"
    # A team's own copy of the releases (`compute_connect.install.adapter.DOWNLOAD_URL_ENV`), set on this server.
    root = (os.environ.get("PROBE_NODE_DOWNLOAD_URL") or "").strip().rstrip("/")
    if root:
        env += f" PROBE_NODE_DOWNLOAD_URL={shlex.quote(root)}"
    script = shlex.quote(f"{root}/probe-node-latest/node.sh") if root else NODE_SCRIPT_URL
    line = (
        f"{MARKER}\n"
        'if [ -z "${KUBERNETES_SERVICE_HOST:-}" ] && [ -d /run/systemd/system ] '
        "&& ! systemctl is-active --quiet probe-node 2>/dev/null; then\n"
        f"  {_CLOUD_FROM_SKYPILOT}\n"
        f"  (curl -fsSL {script} | sudo -n env {env} sh) "
        "|| echo 'probe: probe-node did not install; the job runs without it' >&2\n"
        "fi\n"
    )
    return line + (setup or "")


def build_run(run: str, message: str) -> str:
    """`run` with `echo <message>` first (`sky exec` skips setup, and a recovery re-runs `run`), replacing an earlier
    one. `message` is one line (`outcome.describe_outcome`)."""
    if run.startswith(RUN_MARKER + "\n"):
        run = run.split("\n", 2)[2] if run.count("\n") >= 2 else ""
    return f"{RUN_MARKER}\necho {shlex.quote(message)}\n{run}"
