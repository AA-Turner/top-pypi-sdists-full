from enum import StrEnum


class SiteCustomDomainDnsMode(StrEnum):
    BYO_DNS = "byo_dns"
    KEEP_DNS = "keep_dns"
    MANUAL = "manual"
    NAMESERVERS = "nameservers"
    OUR_ZONE = "our_zone"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
