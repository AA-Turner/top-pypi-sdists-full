from enum import StrEnum


class PartnerProvenPluginReleasePlugin(StrEnum):
    PAGE_BUILDER_SANDWICH = "page-builder-sandwich"
    PAGE_BUILDER_SANDWICH_PREMIUM = "page-builder-sandwich-premium"
    TRANZLY = "tranzly"
    TRANZLY_PREMIUM = "tranzly-premium"
    ZINN_CHAT = "zinn-chat"
    ZINN_FOOTPRINT = "zinn-footprint"

    def __str__(self) -> str:
        return str(self.value)
