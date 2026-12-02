from enum import StrEnum


class ZinnPluginRecommendationCategory(StrEnum):
    BACKUP = "backup"
    CACHE = "cache"
    CHAT = "chat"
    OFFLOAD = "offload"
    SEO = "seo"
    TRANSLATION = "translation"

    def __str__(self) -> str:
        return str(self.value)
