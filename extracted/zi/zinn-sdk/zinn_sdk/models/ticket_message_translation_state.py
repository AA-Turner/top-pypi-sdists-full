from enum import StrEnum


class TicketMessageTranslationState(StrEnum):
    FAILED = "failed"
    NOT_NEEDED = "not_needed"
    TRANSLATED = "translated"

    def __str__(self) -> str:
        return str(self.value)
