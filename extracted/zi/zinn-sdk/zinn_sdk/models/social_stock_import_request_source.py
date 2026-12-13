from enum import StrEnum


class SocialStockImportRequestSource(StrEnum):
    PIXABAY = "pixabay"
    WIKIMEDIA = "wikimedia"

    def __str__(self) -> str:
        return str(self.value)
