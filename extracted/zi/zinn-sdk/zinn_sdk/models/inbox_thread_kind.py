from enum import StrEnum


class InboxThreadKind(StrEnum):
    ACCOUNT = "account"
    CAMPAIGN = "campaign"
    TICKET = "ticket"

    def __str__(self) -> str:
        return str(self.value)
