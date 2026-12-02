from enum import StrEnum


class SmsMarketingCampaignStatus(StrEnum):
    DRAFT = "draft"
    PAUSED = "paused"
    REFUSED = "refused"
    SENDING = "sending"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
