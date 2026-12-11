from enum import StrEnum


class SitePublicCheckState(StrEnum):
    BROKEN = "broken"
    LIVE = "live"
    SPREADING = "spreading"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
