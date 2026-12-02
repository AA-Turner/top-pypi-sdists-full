from enum import StrEnum


class DownloadPartnerPluginPackagePlugin(StrEnum):
    PAGE_BUILDER_SANDWICH = "page-builder-sandwich"
    TRANZLY = "tranzly"
    ZINN_CHAT = "zinn-chat"
    ZINN_FOOTPRINT = "zinn-footprint"

    def __str__(self) -> str:
        return str(self.value)
