from enum import StrEnum


class PartnerOrderLineKind(StrEnum):
    AGED_DOMAIN = "aged_domain"
    AGED_DOMAIN_TRANSFER = "aged_domain_transfer"
    DOMAIN_REGISTER = "domain_register"
    DOMAIN_TRANSFER = "domain_transfer"
    LOCAL_PRESENCE_ADDON = "local_presence_addon"

    def __str__(self) -> str:
        return str(self.value)
