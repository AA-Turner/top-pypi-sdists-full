from enum import StrEnum


class ComputeServerRegionMoveCarry(StrEnum):
    ANY_CITY = "any_city"
    COPY_FIRST = "copy_first"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
