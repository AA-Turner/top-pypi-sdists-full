from enum import StrEnum


class ListAdsAccountAdsStatus(StrEnum):
    PAUSED = "paused"

    def __str__(self) -> str:
        return str(self.value)
