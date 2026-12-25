"""What kind of computer this is: a laptop, a desktop or a server.

Read from the computer's own firmware, never guessed from its name:

* **Windows** — the SMBIOS table (``GetSystemFirmwareTable``), structure type 3,
  whose chassis code the DMTF standard defines. Windows' own
  ``PowerDeterminePlatformRoleEx`` is not used: on 2026-12-24 it called the
  owner's MSI laptop a desktop, while its chassis code said notebook.
* **Linux** — the same code from ``/sys/class/dmi/id/chassis_type``. WSL and most
  ARM boards have no such file, so they report nothing.
* **macOS** — an internal battery (``pmset -g batt``) makes it a laptop. Newer
  model names ("Mac14,9") no longer say.

``""`` means the computer does not say; readers then show no kind.
"""

from __future__ import annotations

import subprocess
import sys
from functools import lru_cache

FORMS = ("laptop", "desktop", "server")

# arch:deterministic — chassis codes from the DMTF SMBIOS standard (DSP0134, 7.4.1)
_CHASSIS = {
    **dict.fromkeys((8, 9, 10, 14, 30, 31, 32), "laptop"),
    **dict.fromkeys((3, 4, 5, 6, 7, 13, 15, 16, 24, 35, 36), "desktop"),
    **dict.fromkeys((17, 23, 25, 28, 29), "server"),
}
_PMSET_TIMEOUT_S = 5  # arch:deterministic — a hung pmset must not hold the heartbeat


def clean_form(value: object) -> str:
    """The ONE shape the server stores: a known kind, or ``""``."""
    return value if isinstance(value, str) and value in FORMS else ""


def form_from_chassis(code: int) -> str:
    # The top bit only says whether the case has a lock.
    return _CHASSIS.get(code & 0x7F, "")


def form_from_smbios(table: bytes) -> str:
    """Walk the SMBIOS structures to the first system enclosure (type 3)."""
    at = 0
    while at + 4 <= len(table):
        kind, length = table[at], table[at + 1]
        if length < 4 or kind == 127:
            return ""
        if kind == 3 and length > 5 and at + 5 < len(table):
            return form_from_chassis(table[at + 5])
        # Its text strings follow, ended by two zero bytes.
        end = table.find(b"\0\0", at + length)
        if end < 0:
            return ""
        at = end + 2
    return ""


def _windows_smbios() -> bytes:
    import ctypes  # noqa: PLC0415

    provider = int.from_bytes(b"RSMB", "big")
    read = ctypes.windll.kernel32.GetSystemFirmwareTable  # type: ignore[attr-defined]
    size = read(provider, 0, None, 0)
    if not size:
        return b""
    buffer = ctypes.create_string_buffer(size)
    if read(provider, 0, buffer, size) != size:
        return b""
    return buffer.raw[8:]  # after RawSMBIOSData's own header


@lru_cache(maxsize=1)
def machine_form() -> str:
    """This computer's kind. Read once: a laptop stays a laptop."""
    try:
        if sys.platform == "win32":
            return form_from_smbios(_windows_smbios())
        if sys.platform.startswith("linux"):
            with open("/sys/class/dmi/id/chassis_type", encoding="ascii") as fh:
                return form_from_chassis(int(fh.read().strip()))
        if sys.platform == "darwin":
            out = subprocess.run(  # noqa: S603
                ["/usr/bin/pmset", "-g", "batt"], capture_output=True, text=True, timeout=_PMSET_TIMEOUT_S, check=False,
            )
            if out.returncode != 0:
                return ""
            return "laptop" if "InternalBattery" in out.stdout else "desktop"
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return ""
    return ""
