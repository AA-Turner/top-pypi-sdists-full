from enum import StrEnum


class SiteScheduledTaskListUnavailableReason(StrEnum):
    NOT_PAYING = "not_paying"
    PLAN = "plan"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
