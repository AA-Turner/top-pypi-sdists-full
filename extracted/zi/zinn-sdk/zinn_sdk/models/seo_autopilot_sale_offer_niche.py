from enum import StrEnum


class SeoAutopilotSaleOfferNiche(StrEnum):
    ADULT_GAMBLING = "adult_gambling"
    GENERAL = "general"

    def __str__(self) -> str:
        return str(self.value)
