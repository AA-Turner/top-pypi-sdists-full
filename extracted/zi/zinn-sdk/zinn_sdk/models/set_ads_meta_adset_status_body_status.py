from enum import StrEnum


class SetAdsMetaAdsetStatusBodyStatus(StrEnum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"

    def __str__(self) -> str:
        return str(self.value)
