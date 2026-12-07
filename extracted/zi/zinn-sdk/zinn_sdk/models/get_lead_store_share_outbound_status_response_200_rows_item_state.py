from enum import StrEnum


class GetLeadStoreShareOutboundStatusResponse200RowsItemState(StrEnum):
    BOUNCED = "bounced"
    CANCELLED = "cancelled"
    COMPLAINED = "complained"
    QUEUED = "queued"
    REFUSED = "refused"
    REPLIED = "replied"
    SENT = "sent"
    UNSUBSCRIBED = "unsubscribed"

    def __str__(self) -> str:
        return str(self.value)
