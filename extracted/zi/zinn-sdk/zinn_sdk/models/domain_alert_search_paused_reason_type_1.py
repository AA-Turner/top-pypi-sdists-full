from enum import StrEnum


class DomainAlertSearchPausedReasonType1(StrEnum):
    BY_YOU = "by_you"
    OVER_PLAN = "over_plan"

    def __str__(self) -> str:
        return str(self.value)
