from enum import StrEnum


class SiteVitalsOpportunityOwner(StrEnum):
    PLATFORM = "platform"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
