"""boot: which boot of this computer it is, to tell a reboot from a restart."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

#: Two macOS boot times this close are one boot: the clock is corrected after a start.
BOOT_SLACK_S = 120.0


def get_boot_id() -> str | None:
    """This boot's id: Linux's `boot_id`, macOS's `kern.boottime`. None when
    unknown. Never raises."""
    try:
        if sys.platform.startswith("linux"):
            return Path("/proc/sys/kernel/random/boot_id").read_text(encoding="utf-8").strip() or None
        if sys.platform == "darwin":
            out = subprocess.run(  # noqa: S603 -- a fixed system binary, no shell
                ["/usr/sbin/sysctl", "-n", "kern.boottime"], capture_output=True, text=True, timeout=2, check=False,
            ).stdout
            found = re.search(r"sec\s*=\s*(\d+)", out)
            return f"boottime:{found.group(1)}" if found else None
    except Exception:  # noqa: BLE001 -- unknown: never called a reboot
        return None
    return None


def is_same_boot(first: object, second: object) -> bool | None:
    """Do two `get_boot_id` readings name one boot? None when either is unknown."""
    if not isinstance(first, str) or not isinstance(second, str) or not first or not second:
        return None
    if first.startswith("boottime:") and second.startswith("boottime:"):
        try:
            return abs(float(first[9:]) - float(second[9:])) <= BOOT_SLACK_S
        except ValueError:
            return first == second
    return first == second
