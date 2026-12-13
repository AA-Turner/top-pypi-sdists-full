from enum import StrEnum


class SearchSocialStockSource(StrEnum):
    PIXABAY = "pixabay"
    WIKIMEDIA = "wikimedia"

    def __str__(self) -> str:
        return str(self.value)
