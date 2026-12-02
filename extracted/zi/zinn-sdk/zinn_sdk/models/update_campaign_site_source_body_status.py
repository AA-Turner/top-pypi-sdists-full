from enum import StrEnum


class UpdateCampaignSiteSourceBodyStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"

    def __str__(self) -> str:
        return str(self.value)
