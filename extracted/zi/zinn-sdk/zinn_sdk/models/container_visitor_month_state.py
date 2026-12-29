from enum import StrEnum


class ContainerVisitorMonthState(StrEnum):
    MEASURED = "measured"
    SO_FAR = "so_far"

    def __str__(self) -> str:
        return str(self.value)
