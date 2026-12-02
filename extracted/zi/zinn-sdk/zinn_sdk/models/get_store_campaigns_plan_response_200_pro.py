from enum import StrEnum


class GetStoreCampaignsPlanResponse200Pro(StrEnum):
    ACTIVE = "active"
    LAPSED = "lapsed"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
