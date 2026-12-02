from enum import StrEnum


class SiteProviderOptionsEdgeCdn(StrEnum):
    BYO_ONLY = "byo_only"
    FULL = "full"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
