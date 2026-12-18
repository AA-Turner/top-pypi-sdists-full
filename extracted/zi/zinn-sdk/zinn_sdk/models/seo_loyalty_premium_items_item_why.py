from enum import StrEnum


class SeoLoyaltyPremiumItemsItemWhy(StrEnum):
    AI = "ai"
    BUSINESS = "business"
    COUNTRY = "country"
    EDITED = "edited"
    LAUNCH = "launch"
    LEGAL = "legal"
    SMALL = "small"

    def __str__(self) -> str:
        return str(self.value)
