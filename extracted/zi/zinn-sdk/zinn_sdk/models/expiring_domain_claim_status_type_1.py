from enum import StrEnum


class ExpiringDomainClaimStatusType1(StrEnum):
    CLAIMED = "claimed"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)
