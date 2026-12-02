from enum import StrEnum


class AdsPacingStrategy(StrEnum):
    DAY_OF_WEEK = "day_of_week"
    EVEN = "even"
    FRONT_LOADED = "front_loaded"

    def __str__(self) -> str:
        return str(self.value)
