from enum import StrEnum


class InboxModeMode(StrEnum):
    INBOX = "inbox"

    def __str__(self) -> str:
        return str(self.value)
