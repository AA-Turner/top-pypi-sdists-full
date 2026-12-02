from enum import StrEnum


class SeoV2CatalogueOwnedItemStatus(StrEnum):
    AWAITING_STAFF = "awaiting_staff"
    COMPLETED = "completed"
    FULFILLING = "fulfilling"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
