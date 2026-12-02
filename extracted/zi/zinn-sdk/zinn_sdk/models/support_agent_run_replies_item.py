from enum import StrEnum


class SupportAgentRunRepliesItem(StrEnum):
    ANSWER = "answer"
    HOLDING = "holding"
    NEEDS_STAFF = "needs-staff"

    def __str__(self) -> str:
        return str(self.value)
