from enum import StrEnum


class AdsUniversalNegativesSyncNetwork(StrEnum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"

    def __str__(self) -> str:
        return str(self.value)
