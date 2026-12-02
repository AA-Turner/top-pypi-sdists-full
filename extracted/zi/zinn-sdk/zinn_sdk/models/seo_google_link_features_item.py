from enum import StrEnum


class SeoGoogleLinkFeaturesItem(StrEnum):
    ANALYTICS = "analytics"
    BUSINESS = "business"
    INDEXING = "indexing"
    SEARCH_CONSOLE = "search_console"

    def __str__(self) -> str:
        return str(self.value)
