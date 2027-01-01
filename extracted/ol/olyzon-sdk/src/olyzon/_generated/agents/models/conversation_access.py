from enum import StrEnum


class ConversationAccess(StrEnum):
    NONE = "none"
    OWNER = "owner"
    VIEW = "view"

    def __str__(self) -> str:
        return str(self.value)
