from enum import StrEnum


class SiteSubdomainListCounts(StrEnum):
    SITE_SLOTS = "site_slots"
    SUBDOMAINS = "subdomains"

    def __str__(self) -> str:
        return str(self.value)
