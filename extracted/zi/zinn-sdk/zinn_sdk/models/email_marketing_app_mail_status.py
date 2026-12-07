from enum import StrEnum


class EmailMarketingAppMailStatus(StrEnum):
    FAILED = "failed"
    SENT = "sent"
    SUPPRESSED = "suppressed"

    def __str__(self) -> str:
        return str(self.value)
