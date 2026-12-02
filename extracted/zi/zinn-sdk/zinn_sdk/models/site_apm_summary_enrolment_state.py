from enum import StrEnum


class SiteApmSummaryEnrolmentState(StrEnum):
    ENROLLED = "enrolled"
    REFUSED = "refused"
    UNKNOWN = "unknown"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
