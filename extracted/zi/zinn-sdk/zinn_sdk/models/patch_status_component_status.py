from enum import StrEnum


class PatchStatusComponentStatus(StrEnum):
    BEHIND = "behind"
    CURRENT = "current"
    GATED = "gated"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
