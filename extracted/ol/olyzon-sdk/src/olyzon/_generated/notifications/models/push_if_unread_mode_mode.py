from enum import StrEnum


class PushIfUnreadModeMode(StrEnum):
    PUSH_IF_UNREAD = "push-if-unread"

    def __str__(self) -> str:
        return str(self.value)
