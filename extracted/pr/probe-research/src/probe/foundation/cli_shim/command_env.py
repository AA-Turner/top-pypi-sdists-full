"""The environment a command runs with in its service: this process's, but naming the machine's Probe where the command's
work is on that (service-only D13: another copy's `probe` runs on a service of its own)."""

from __future__ import annotations

import os
import sys

from probe.foundation.own_install import is_own_install
from probe.foundation.service_api import paths
from probe.foundation.service_api.lasting_python import is_launcher_copy

#: They put right or remove this computer's whole Probe, whichever copy asks.
WHOLE_PROBE_COMMANDS = frozenset({"repair", "uninstall"})


def build_command_env(command: str | None, machine_commands: frozenset[str]) -> dict[str, str]:
    """A launcher's temporary copy (`npx -y probe-research@latest`) is nobody's Probe: its `machine_commands` are about
    the machine's. In its own service's folder `repair` recorded the new install where nothing looks, and `uninstall`
    took the other machines' folders on a shared home for its own. A checkout's `install` stays with it (#4304), and a
    second own install's (another UV_TOOL_DIR) `repair`: that one never is the machine's."""
    env = {name: value for name, value in os.environ.items() if name != paths.HOST_ROOT_ENV}
    is_machines = command in WHOLE_PROBE_COMMANDS or (command in machine_commands and is_launcher_copy(sys.prefix))
    if command == "repair" and is_own_install():
        is_machines = False
    if is_machines and paths.is_copy_root():
        env[paths.HOST_ROOT_ENV] = env.pop(paths.SERVICE_ROOT_ENV)
    return env
