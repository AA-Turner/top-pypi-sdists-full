from enum import StrEnum


class MailRecipientCaseRelayState(StrEnum):
    LIVE = "live"
    NOT_LIVE = "not_live"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
