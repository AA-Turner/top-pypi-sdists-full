from enum import StrEnum


class ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItemReason(StrEnum):
    BOUNCED = "bounced"
    COMPLAINED = "complained"
    UNSUBSCRIBED = "unsubscribed"

    def __str__(self) -> str:
        return str(self.value)
