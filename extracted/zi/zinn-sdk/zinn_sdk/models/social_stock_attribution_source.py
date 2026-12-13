from enum import StrEnum


class SocialStockAttributionSource(StrEnum):
    PIXABAY = "pixabay"
    WIKIMEDIA = "wikimedia"

    def __str__(self) -> str:
        return str(self.value)
