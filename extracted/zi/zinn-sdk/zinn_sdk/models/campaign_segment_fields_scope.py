from enum import StrEnum


class CampaignSegmentFieldsScope(StrEnum):
    PLATFORM = "platform"
    RESELLER = "reseller"

    def __str__(self) -> str:
        return str(self.value)
