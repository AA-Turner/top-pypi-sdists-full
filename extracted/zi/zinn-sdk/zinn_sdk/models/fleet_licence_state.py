from enum import StrEnum


class FleetLicenceState(StrEnum):
    EXPIRED = "expired"
    NONE = "none"
    OK = "ok"
    SOON = "soon"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
