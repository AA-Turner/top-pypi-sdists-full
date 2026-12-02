from enum import StrEnum


class StartSeoGoogleBodyFeaturesItem(StrEnum):
    ANALYTICS = "analytics"
    BUSINESS = "business"
    INDEXING = "indexing"
    SEARCH_CONSOLE = "search_console"

    def __str__(self) -> str:
        return str(self.value)
