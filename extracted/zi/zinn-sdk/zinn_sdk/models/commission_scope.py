from enum import StrEnum


class CommissionScope(StrEnum):
    LISTING_TYPE = "listing_type"
    PLATFORM = "platform"
    VENDOR = "vendor"
    VENDOR_LISTING_TYPE = "vendor_listing_type"

    def __str__(self) -> str:
        return str(self.value)
