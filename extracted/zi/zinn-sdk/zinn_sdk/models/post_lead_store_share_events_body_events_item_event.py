from enum import StrEnum


class PostLeadStoreShareEventsBodyEventsItemEvent(StrEnum):
    BOUNCED = "bounced"
    COMPLAINED = "complained"
    MAILED = "mailed"
    REPLIED = "replied"
    UNSUBSCRIBED = "unsubscribed"

    def __str__(self) -> str:
        return str(self.value)
