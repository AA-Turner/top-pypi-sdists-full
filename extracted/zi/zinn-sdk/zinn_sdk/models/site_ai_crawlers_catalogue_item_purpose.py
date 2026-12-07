from enum import StrEnum


class SiteAiCrawlersCatalogueItemPurpose(StrEnum):
    SEARCH = "search"
    TRAINING = "training"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
