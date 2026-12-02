from enum import StrEnum


class MarketplaceProjectState(StrEnum):
    AWARDED = "awarded"
    CLOSED = "closed"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
