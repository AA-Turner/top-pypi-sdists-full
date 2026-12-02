from enum import StrEnum


class OffsiteDestinationStatus(StrEnum):
    FAILING = "failing"
    WORKING = "working"

    def __str__(self) -> str:
        return str(self.value)
