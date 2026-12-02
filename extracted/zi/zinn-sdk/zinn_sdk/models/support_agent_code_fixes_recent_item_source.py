from enum import StrEnum


class SupportAgentCodeFixesRecentItemSource(StrEnum):
    LOG_REVIEW = "log_review"
    TICKET = "ticket"

    def __str__(self) -> str:
        return str(self.value)
