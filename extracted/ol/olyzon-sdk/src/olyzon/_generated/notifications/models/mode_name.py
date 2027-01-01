from enum import StrEnum


class ModeName(StrEnum):
    ESCALATE = "escalate"
    INBOX = "inbox"
    NONE = "none"
    PUSH_IF_INACTIVE = "push-if-inactive"
    PUSH_IF_UNREAD = "push-if-unread"

    def __str__(self) -> str:
        return str(self.value)
