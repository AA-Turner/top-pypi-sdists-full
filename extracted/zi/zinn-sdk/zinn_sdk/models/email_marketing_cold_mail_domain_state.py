from enum import StrEnum


class EmailMarketingColdMailDomainState(StrEnum):
    ACTIVE = "active"
    CONNECTING = "connecting"
    HELD = "held"
    NS_PENDING = "ns_pending"

    def __str__(self) -> str:
        return str(self.value)
