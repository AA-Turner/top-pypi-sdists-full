from enum import StrEnum


class TicketKindValue(StrEnum):
    BUG_REPORT = "bug_report"
    FEATURE_REQUEST = "feature_request"
    PROBLEM = "problem"
    SUGGESTION = "suggestion"

    def __str__(self) -> str:
        return str(self.value)
