"""Which machine this is: the OS's trustworthy id, the hostname, and the service folder's key.

`os_id` is `device_identity`'s rule: the machine-id only outside a container and only when it
looks like one (an image's baked id names the image; `uninitialized` and all-zero ids name a
fleet). `service_key` is `paths.machine_key`, kept as it always was wherever it is unique and
salted with the hostname only where another host claimed it on this home (audit 12-13 D13):
`paths.py` is byte-copied into the hooks and the tap, so the rule lives there.
"""

from __future__ import annotations

import re
import socket
import sys
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.identity.environment import get_environment

#: A machine id must look like one: systemd writes `uninitialized` on first boot, and some VMs
#: give all zeros; both are shared by every host in that state.
_MACHINE_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_DEGENERATE_MACHINE_IDS = frozenset({"0" * 32})


def is_usable_machine_id(value: str) -> bool:
    """Does `value` identify ONE machine, rather than a class of them?"""
    return bool(_MACHINE_ID_RE.fullmatch(value)) and value not in _DEGENERATE_MACHINE_IDS


def read_linux_machine_id() -> str:
    """Linux's machine-id when this process is not in a container and it is usable, else ""."""
    from probe.foundation.service_api import paths

    if get_environment().has_runtime_mark:
        return ""
    for candidate in paths.MACHINE_ID_FILES:
        try:
            value = Path(candidate).read_text(encoding="utf-8").strip()
        except (OSError, ValueError):
            continue
        if is_usable_machine_id(value):
            return value
    return ""


@dataclass(frozen=True)
class MachineIdentity:
    #: The OS's id for this one machine (`device_identity`'s rule); "" when none is trustworthy.
    os_id: str
    hostname: str
    #: This machine's service folder name (`paths.machine_key`).
    service_key: str
    #: Another host on this home has this machine's id (a cloned one): `service_key` is salted.
    is_id_shared: bool

    @property
    def condition_hosts(self) -> tuple[str, ...]:
        """What systemd's `ConditionHost=` lines (all must match) name: the machine-id, which two
        machines with one default hostname do not share, and the hostname, which a cloned id's
        hosts do not share (audit D13: the first host's units would start on every clone). A
        renamed host's units wait for its service's next start, which rewrites them."""
        from probe.foundation.service_api import paths

        found = paths.machine_id()
        return (found, self.hostname) if self.hostname and self.hostname != found else (found,)


def get_machine() -> MachineIdentity:
    from probe.foundation.service_api import paths

    if sys.platform == "darwin":  # the hardware UUID; the hostname only when there is none
        found = paths.machine_id()
        os_id = found if found != socket.gethostname() else ""
    else:
        os_id = read_linux_machine_id()
    return MachineIdentity(os_id=os_id, hostname=socket.gethostname(), service_key=paths.machine_key(),
                           is_id_shared=paths.is_machine_key_shared())
