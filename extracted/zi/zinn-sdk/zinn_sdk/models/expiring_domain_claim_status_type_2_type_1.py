from enum import StrEnum


class ExpiringDomainClaimStatusType2Type1(StrEnum):
    CLAIMED = "claimed"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)
