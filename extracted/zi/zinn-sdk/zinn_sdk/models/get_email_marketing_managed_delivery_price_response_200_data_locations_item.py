from enum import StrEnum


class GetEmailMarketingManagedDeliveryPriceResponse200DataLocationsItem(StrEnum):
    EU = "eu"
    GLOBAL = "global"

    def __str__(self) -> str:
        return str(self.value)
