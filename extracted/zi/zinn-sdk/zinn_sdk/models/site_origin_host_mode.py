from enum import StrEnum


class SiteOriginHostMode(StrEnum):
    CUSTOMER_DNS = "customer_dns"
    ORIGIN_DOMAIN = "origin_domain"
    OWN_DNS = "own_dns"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
