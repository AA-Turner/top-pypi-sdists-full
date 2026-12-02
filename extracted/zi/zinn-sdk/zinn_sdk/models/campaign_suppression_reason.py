from enum import StrEnum


class CampaignSuppressionReason(StrEnum):
    BOUNCED = "bounced"
    COMPLAINED = "complained"
    STAFF_BLOCKED = "staff_blocked"
    UNSUBSCRIBED = "unsubscribed"

    def __str__(self) -> str:
        return str(self.value)
