from enum import StrEnum


class SeoAutopilotOfferNiche(StrEnum):
    ADULT_GAMBLING = "adult_gambling"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
