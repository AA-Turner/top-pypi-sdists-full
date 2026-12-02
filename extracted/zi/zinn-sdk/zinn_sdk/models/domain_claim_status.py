from enum import StrEnum


class DomainClaimStatus(StrEnum):
    CLAIMED = "claimed"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)
