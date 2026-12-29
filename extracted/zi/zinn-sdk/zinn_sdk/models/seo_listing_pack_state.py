from enum import StrEnum


class SeoListingPackState(StrEnum):
    AWAITING_BRAND = "awaiting_brand"
    CLOSED = "closed"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
