from enum import StrEnum


class InstallSiteZinnPluginBodyPlugin(StrEnum):
    ZINN_BACKUPS = "zinn-backups"
    ZINN_CACHE = "zinn-cache"
    ZINN_CHAT = "zinn-chat"
    ZINN_OFFLOAD = "zinn-offload"
    ZINN_SEO = "zinn-seo"
    ZINN_TRANSLATE = "zinn-translate"

    def __str__(self) -> str:
        return str(self.value)
