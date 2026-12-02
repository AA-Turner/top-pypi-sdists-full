from enum import StrEnum


class AdsVideoReadingType0Kind(StrEnum):
    VIDEO = "video"

    def __str__(self) -> str:
        return str(self.value)
