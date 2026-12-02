from enum import StrEnum


class FootprintRunDetailPluginRecommendationsItemCategory(StrEnum):
    BACKUP = "backup"
    CACHE = "cache"
    CHAT = "chat"
    OFFLOAD = "offload"
    SEO = "seo"
    TRANSLATION = "translation"

    def __str__(self) -> str:
        return str(self.value)
