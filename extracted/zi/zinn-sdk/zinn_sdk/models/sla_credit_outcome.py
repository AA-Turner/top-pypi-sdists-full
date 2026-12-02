from enum import StrEnum


class SlaCreditOutcome(StrEnum):
    MEASURED = "measured"
    UNADJUDICABLE = "unadjudicable"

    def __str__(self) -> str:
        return str(self.value)
