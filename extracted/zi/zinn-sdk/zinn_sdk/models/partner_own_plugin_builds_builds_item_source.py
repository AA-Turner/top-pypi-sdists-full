from enum import StrEnum


class PartnerOwnPluginBuildsBuildsItemSource(StrEnum):
    CHANNEL = "channel"
    FREEMIUS = "freemius"
    FREEMIUS_PREMIUM = "freemius-premium"
    WPORG = "wporg"

    def __str__(self) -> str:
        return str(self.value)
