from enum import StrEnum


class ExtraPurchaseSource(StrEnum):
    V1 = "v1"
    VALUE_0 = ""
    ZINNHUB = "zinnhub"

    def __str__(self) -> str:
        return str(self.value)
