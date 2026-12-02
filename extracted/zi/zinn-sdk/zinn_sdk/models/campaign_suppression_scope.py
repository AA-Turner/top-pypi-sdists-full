from enum import StrEnum


class CampaignSuppressionScope(StrEnum):
    OWN = "own"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
