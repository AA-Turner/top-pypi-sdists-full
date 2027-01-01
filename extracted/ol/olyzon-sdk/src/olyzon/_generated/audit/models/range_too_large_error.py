from enum import StrEnum


class RangeTooLargeError(StrEnum):
    RANGE_TOO_LARGE = "range_too_large"

    def __str__(self) -> str:
        return str(self.value)
