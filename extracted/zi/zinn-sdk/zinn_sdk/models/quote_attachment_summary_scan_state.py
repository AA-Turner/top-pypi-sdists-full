from enum import StrEnum


class QuoteAttachmentSummaryScanState(StrEnum):
    CLEAN = "clean"
    ERROR = "error"
    INFECTED = "infected"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
