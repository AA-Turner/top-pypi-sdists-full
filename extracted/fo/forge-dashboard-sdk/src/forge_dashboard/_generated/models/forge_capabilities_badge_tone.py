from enum import StrEnum

class ForgeCapabilitiesBadgeTone(StrEnum):
    NONE = "none"
    ORANGE = "orange"
    SLATE = "slate"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
