from enum import StrEnum


class AdsChatChannelLastStatus(StrEnum):
    FAILED = "failed"
    SENT = "sent"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
