from enum import StrEnum


class SiteWordPressHardeningCheckSource(StrEnum):
    FIREWALL = "firewall"
    INFO = "info"
    PLATFORM = "platform"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
