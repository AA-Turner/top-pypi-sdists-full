from enum import StrEnum


class ResellerBrandWriteDensity(StrEnum):
    COMFORTABLE = "comfortable"
    COMPACT = "compact"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
