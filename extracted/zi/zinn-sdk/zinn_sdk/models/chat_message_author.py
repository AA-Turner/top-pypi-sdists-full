from enum import StrEnum


class ChatMessageAuthor(StrEnum):
    ASSISTANT = "assistant"
    OPERATOR = "operator"
    SYSTEM = "system"
    VISITOR = "visitor"

    def __str__(self) -> str:
        return str(self.value)
