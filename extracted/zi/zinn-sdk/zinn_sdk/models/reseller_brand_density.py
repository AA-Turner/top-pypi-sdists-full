from enum import StrEnum


class ResellerBrandDensity(StrEnum):
    COMFORTABLE = "comfortable"
    COMPACT = "compact"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
