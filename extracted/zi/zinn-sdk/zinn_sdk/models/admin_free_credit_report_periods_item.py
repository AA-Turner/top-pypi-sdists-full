from enum import StrEnum


class AdminFreeCreditReportPeriodsItem(StrEnum):
    ALL = "all"
    TODAY = "today"
    VALUE_1 = "7d"
    VALUE_2 = "30d"

    def __str__(self) -> str:
        return str(self.value)
