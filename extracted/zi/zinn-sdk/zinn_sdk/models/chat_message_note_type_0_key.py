from enum import StrEnum


class ChatMessageNoteType0Key(StrEnum):
    OPERATOR_JOINED = "operator_joined"
    TRANSFERRED_COLLEAGUE = "transferred_colleague"
    TRANSFERRED_TO = "transferred_to"

    def __str__(self) -> str:
        return str(self.value)
