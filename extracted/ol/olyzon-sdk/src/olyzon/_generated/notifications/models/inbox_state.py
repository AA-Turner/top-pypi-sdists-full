from enum import StrEnum


class InboxState(StrEnum):
    ARCHIVED = "archived"
    READ = "read"
    UNREAD = "unread"

    def __str__(self) -> str:
        return str(self.value)
