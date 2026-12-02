from enum import StrEnum


class ResellerBrandWriteCornerRadius(StrEnum):
    SOFT = "soft"
    SQUARE = "square"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
