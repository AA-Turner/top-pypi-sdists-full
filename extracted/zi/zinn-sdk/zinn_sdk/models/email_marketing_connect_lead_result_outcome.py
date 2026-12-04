from enum import StrEnum


class EmailMarketingConnectLeadResultOutcome(StrEnum):
    CONTACT = "contact"
    FULL = "full"
    JOINED = "joined"
    PENDING = "pending"
    SUPPRESSED = "suppressed"

    def __str__(self) -> str:
        return str(self.value)
