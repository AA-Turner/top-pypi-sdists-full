from enum import StrEnum


class DomainForwardReadingIneligibleReasonType2Type1(StrEnum):
    DNS_EXTERNAL = "dns_external"
    NO_ZONE = "no_zone"
    SITE_ATTACHED = "site_attached"

    def __str__(self) -> str:
        return str(self.value)
