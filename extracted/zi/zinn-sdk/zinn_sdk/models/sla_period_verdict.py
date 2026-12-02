from enum import StrEnum


class SlaPeriodVerdict(StrEnum):
    MET = "met"
    MISSED = "missed"
    UNADJUDICABLE = "unadjudicable"

    def __str__(self) -> str:
        return str(self.value)
