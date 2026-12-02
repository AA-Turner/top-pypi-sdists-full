from enum import StrEnum


class VisibilityRunPriceFunding(StrEnum):
    CREDITS = "credits"
    INCLUDED = "included"
    PER_UNIT = "per_unit"

    def __str__(self) -> str:
        return str(self.value)
