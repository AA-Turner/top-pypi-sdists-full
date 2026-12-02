from enum import StrEnum


class EmailMarketingColdReplyAnswerStatus(StrEnum):
    FAILED = "failed"
    QUEUED = "queued"
    SENT = "sent"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
