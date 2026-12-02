from enum import StrEnum


class CampaignSegmentPreviewScope(StrEnum):
    PLATFORM = "platform"
    RESELLER = "reseller"

    def __str__(self) -> str:
        return str(self.value)
