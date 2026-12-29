from enum import StrEnum


class ContainerVisitorDayState(StrEnum):
    MEASURED = "measured"
    NOT_MEASURED = "not_measured"
    SO_FAR = "so_far"

    def __str__(self) -> str:
        return str(self.value)
