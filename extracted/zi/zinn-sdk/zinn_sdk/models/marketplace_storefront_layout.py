from enum import StrEnum


class MarketplaceStorefrontLayout(StrEnum):
    COMPACT = "compact"
    PROVIDER = "provider"
    SHOWCASE = "showcase"
    TABLE = "table"

    def __str__(self) -> str:
        return str(self.value)
