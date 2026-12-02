from enum import StrEnum


class MarketplaceSearchResultRetrievalItem(StrEnum):
    LEXICAL = "lexical"
    SEMANTIC = "semantic"
    TRIGRAM = "trigram"

    def __str__(self) -> str:
        return str(self.value)
