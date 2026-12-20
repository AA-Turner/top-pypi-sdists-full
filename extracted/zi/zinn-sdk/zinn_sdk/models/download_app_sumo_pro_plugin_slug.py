from enum import StrEnum


class DownloadAppSumoProPluginSlug(StrEnum):
    PAGE_BUILDER_SANDWICH = "page-builder-sandwich"
    TRANZLY = "tranzly"
    ZINN_BACKUPS_PRO = "zinn-backups-pro"
    ZINN_CACHE_PRO = "zinn-cache-pro"
    ZINN_CHAT = "zinn-chat"
    ZINN_SEO = "zinn-seo"

    def __str__(self) -> str:
        return str(self.value)
