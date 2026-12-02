from enum import StrEnum


class CampaignSegmentPreviewRequestPurpose(StrEnum):
    MARKETING = "marketing"
    TRANSACTIONAL = "transactional"

    def __str__(self) -> str:
        return str(self.value)
