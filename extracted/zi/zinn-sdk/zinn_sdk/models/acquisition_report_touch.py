from enum import StrEnum


class AcquisitionReportTouch(StrEnum):
    FIRST = "first"
    LAST = "last"

    def __str__(self) -> str:
        return str(self.value)
