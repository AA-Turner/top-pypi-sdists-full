from enum import StrEnum


class SiteAiCrawlerRulesUpdateRulesAdditionalProperty(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"

    def __str__(self) -> str:
        return str(self.value)
