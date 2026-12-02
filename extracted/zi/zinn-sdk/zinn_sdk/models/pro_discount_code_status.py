from enum import StrEnum


class ProDiscountCodeStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REDEEMED = "redeemed"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)
