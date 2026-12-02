from enum import StrEnum


class GetAdminConversionsDimension(StrEnum):
    CAMPAIGN = "campaign"
    CHANNEL = "channel"
    KIND = "kind"
    MEDIUM = "medium"
    PRODUCT = "product"
    SITE = "site"
    SOURCE = "source"

    def __str__(self) -> str:
        return str(self.value)
