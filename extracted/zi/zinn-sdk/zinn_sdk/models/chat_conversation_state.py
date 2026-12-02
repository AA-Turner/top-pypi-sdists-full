from enum import StrEnum


class ChatConversationState(StrEnum):
    AI = "ai"
    CLOSED = "closed"
    OFFLINE = "offline"
    OPEN = "open"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
