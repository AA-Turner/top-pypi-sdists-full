from enum import StrEnum


class ExtraPurchaseCreateSource(StrEnum):
    V1 = "v1"
    ZINNHUB = "zinnhub"

    def __str__(self) -> str:
        return str(self.value)
