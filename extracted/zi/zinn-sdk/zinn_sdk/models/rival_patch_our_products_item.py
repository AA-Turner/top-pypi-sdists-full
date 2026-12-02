from enum import StrEnum


class RivalPatchOurProductsItem(StrEnum):
    PBS = "pbs"
    TRANZLY = "tranzly"
    ZINN_BACKUPS = "zinn-backups"
    ZINN_CACHE = "zinn-cache"
    ZINN_CHAT = "zinn-chat"
    ZINN_CONNECTOR = "zinn-connector"
    ZINN_FOOTPRINT = "zinn-footprint"
    ZINN_MIGRATE = "zinn-migrate"
    ZINN_OFFLOAD = "zinn-offload"
    ZINN_SEO = "zinn-seo"
    ZINN_TRANSLATE = "zinn-translate"

    def __str__(self) -> str:
        return str(self.value)
