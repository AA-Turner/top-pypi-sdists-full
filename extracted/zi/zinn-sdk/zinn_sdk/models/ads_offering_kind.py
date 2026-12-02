from enum import StrEnum


class AdsOfferingKind(StrEnum):
    AFFILIATE_OFFER = "affiliate_offer"
    APP = "app"
    EVENT = "event"
    LEAD_FORM = "lead_form"
    LOCATION = "location"
    OTHER = "other"
    PRODUCT = "product"
    SERVICE = "service"
    WEBSITE = "website"

    def __str__(self) -> str:
        return str(self.value)
