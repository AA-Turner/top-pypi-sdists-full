from enum import StrEnum


class SiteCdnUsageCapSource(StrEnum):
    DEFAULT = "default"
    OVERRIDE = "override"
    PREMIUM = "premium"
    UPGRADED = "upgraded"

    def __str__(self) -> str:
        return str(self.value)
