from enum import StrEnum


class ComputeServerRightSizeState(StrEnum):
    NOT_ENOUGH_DATA = "not_enough_data"
    OVERSIZED = "oversized"
    RIGHT = "right"
    UNDERSIZED = "undersized"

    def __str__(self) -> str:
        return str(self.value)
