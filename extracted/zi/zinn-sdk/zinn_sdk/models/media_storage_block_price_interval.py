from enum import StrEnum


class MediaStorageBlockPriceInterval(StrEnum):
    MONTH = "month"

    def __str__(self) -> str:
        return str(self.value)
