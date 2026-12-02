from enum import StrEnum


class ListEmailMarketingColdRepliesKind(StrEnum):
    AUTO_REPLY = "auto_reply"
    BOUNCE = "bounce"
    REPLY = "reply"
    UNSUBSCRIBE = "unsubscribe"

    def __str__(self) -> str:
        return str(self.value)
