from enum import StrEnum


class MarketplaceConversationContext(StrEnum):
    DIRECT = "direct"
    ORDER = "order"
    PRESALES = "presales"

    def __str__(self) -> str:
        return str(self.value)
