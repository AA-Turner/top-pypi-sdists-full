from enum import StrEnum


class PartnerProvenPluginReleaseBasePlugin(StrEnum):
    PAGE_BUILDER_SANDWICH = "page-builder-sandwich"
    TRANZLY = "tranzly"

    def __str__(self) -> str:
        return str(self.value)
