from enum import StrEnum


class AgencyBoardQuestionStatus(StrEnum):
    ANSWERED = "answered"
    CANCELLED = "cancelled"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
