from enum import StrEnum


class ApplyInboxActionBodyKind(StrEnum):
    ACCOUNT = "account"
    CAMPAIGN = "campaign"
    TICKET = "ticket"

    def __str__(self) -> str:
        return str(self.value)
