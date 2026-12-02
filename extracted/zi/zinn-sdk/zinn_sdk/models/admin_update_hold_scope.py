from enum import StrEnum


class AdminUpdateHoldScope(StrEnum):
    FLEET = "fleet"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
