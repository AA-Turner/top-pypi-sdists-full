from enum import StrEnum


class VisibilityAuditFixOfferType0Currency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
