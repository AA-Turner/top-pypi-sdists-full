from enum import StrEnum


class ConnectionDependantsBlockersItem(StrEnum):
    DNS_SITES = "dns_sites"
    FOOTPRINT_FREE_CDN = "footprint_free_cdn"
    PANELS = "panels"

    def __str__(self) -> str:
        return str(self.value)
