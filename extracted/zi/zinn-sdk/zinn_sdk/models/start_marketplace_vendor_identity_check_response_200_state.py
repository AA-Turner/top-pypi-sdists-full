from enum import StrEnum


class StartMarketplaceVendorIdentityCheckResponse200State(StrEnum):
    CANCELED = "canceled"
    CREATED = "created"
    PROCESSING = "processing"
    REQUIRES_INPUT = "requires_input"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
