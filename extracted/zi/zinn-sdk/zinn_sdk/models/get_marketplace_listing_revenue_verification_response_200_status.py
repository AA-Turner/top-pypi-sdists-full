from enum import StrEnum


class GetMarketplaceListingRevenueVerificationResponse200Status(StrEnum):
    ACTIVE = "active"
    LAPSED = "lapsed"
    NOT_CONNECTED = "not_connected"
    ONE_OFF = "one_off"

    def __str__(self) -> str:
        return str(self.value)
