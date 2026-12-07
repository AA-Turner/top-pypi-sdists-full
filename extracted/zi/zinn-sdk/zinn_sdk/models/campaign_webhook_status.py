from enum import StrEnum


class CampaignWebhookStatus(StrEnum):
    ENABLED = "enabled"
    PAUSED = "paused"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
