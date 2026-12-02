from enum import StrEnum


class TicketMergeReason(StrEnum):
    AUTO_MAIL = "auto_mail"
    DUPLICATE = "duplicate"
    OPEN_LIMIT = "open_limit"

    def __str__(self) -> str:
        return str(self.value)
