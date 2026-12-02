from enum import StrEnum


class MarketplaceHandoverActionAction(StrEnum):
    CONFIRM = "confirm"
    FLAG = "flag"
    TRANSFERRED = "transferred"

    def __str__(self) -> str:
        return str(self.value)
