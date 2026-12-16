from enum import StrEnum


class PartnerDomainItemKind(StrEnum):
    AGED_DOMAIN = "aged_domain"
    DOMAIN_REGISTER = "domain_register"
    DOMAIN_TRANSFER = "domain_transfer"
    LOCAL_PRESENCE_ADDON = "local_presence_addon"

    def __str__(self) -> str:
        return str(self.value)
