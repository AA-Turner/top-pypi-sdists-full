"""Why a run stores no hardware readings, when Probe knows it.

Standard library only."""

from __future__ import annotations

from ...compat import StrEnum


class HardwareGap(StrEnum):
    """`Run.hardware_gap`; null when nothing explains it, or nothing is missing."""

    #: Its job joined a run someone else opened, with a Probe SDK that sent no readings then.
    OLD_SDK = "old_sdk"


#: The first Probe SDK whose job sends hardware readings when it joins a run (#7494). An older one sends them only from a run
#: it opened itself.
JOINED_HARDWARE_SDK = "0.940.0"
