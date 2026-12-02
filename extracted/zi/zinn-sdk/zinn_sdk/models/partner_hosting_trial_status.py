from enum import StrEnum


class PartnerHostingTrialStatus(StrEnum):
    ACTIVE = "active"
    CANCELED = "canceled"
    CONVERTED = "converted"
    EXPIRED = "expired"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
