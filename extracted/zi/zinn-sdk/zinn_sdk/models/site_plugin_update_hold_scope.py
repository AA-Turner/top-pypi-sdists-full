from enum import StrEnum


class SitePluginUpdateHoldScope(StrEnum):
    FLEET = "fleet"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
