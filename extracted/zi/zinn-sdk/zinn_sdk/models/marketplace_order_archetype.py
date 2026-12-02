from enum import StrEnum


class MarketplaceOrderArchetype(StrEnum):
    ASSET_TRANSFER = "asset_transfer"
    DIGITAL = "digital"
    PLACEMENT = "placement"
    SERVICE = "service"

    def __str__(self) -> str:
        return str(self.value)
