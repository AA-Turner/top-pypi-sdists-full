from enum import StrEnum


class FxRateRounding(StrEnum):
    CHARM_99 = "charm_99"
    EXACT = "exact"
    NEAREST_1 = "nearest_1"
    NEAREST_10 = "nearest_10"
    NEAREST_100 = "nearest_100"
    NEAREST_1000 = "nearest_1000"

    def __str__(self) -> str:
        return str(self.value)
