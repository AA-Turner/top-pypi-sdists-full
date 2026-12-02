from enum import StrEnum


class PartnerSiteMoveDnsHolder(StrEnum):
    CUSTOMER_BUNNY = "customer_bunny"
    CUSTOMER_CLOUDFLARE = "customer_cloudflare"
    CUSTOMER_OTHER = "customer_other"
    PARTNER_BUNNY = "partner_bunny"
    PARTNER_CLOUDFLARE = "partner_cloudflare"
    PARTNER_OTHER = "partner_other"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
