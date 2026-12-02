from enum import StrEnum


class AdsCampaignObjectiveRowPlatform(StrEnum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"

    def __str__(self) -> str:
        return str(self.value)
