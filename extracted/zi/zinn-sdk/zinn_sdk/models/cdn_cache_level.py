from enum import StrEnum


class CdnCacheLevel(StrEnum):
    AGGRESSIVE = "aggressive"
    BASIC = "basic"
    SIMPLIFIED = "simplified"

    def __str__(self) -> str:
        return str(self.value)
