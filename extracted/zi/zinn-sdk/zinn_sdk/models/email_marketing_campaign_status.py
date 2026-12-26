from enum import StrEnum


class EmailMarketingCampaignStatus(StrEnum):
    DRAFT = "draft"
    PAUSED = "paused"
    REFUSED = "refused"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
