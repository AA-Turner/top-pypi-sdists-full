from enum import StrEnum


class ResellerBrandNavPosition(StrEnum):
    SIDE = "side"
    TOP = "top"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
