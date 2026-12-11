from enum import StrEnum


class AiReadinessReportFindingsItemStatus(StrEnum):
    FAIL = "fail"
    PASS = "pass"
    UNCHECKED = "unchecked"

    def __str__(self) -> str:
        return str(self.value)
