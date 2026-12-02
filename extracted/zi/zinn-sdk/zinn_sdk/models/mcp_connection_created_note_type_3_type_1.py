from enum import StrEnum


class McpConnectionCreatedNoteType3Type1(StrEnum):
    CHATGPT_NEEDS_OAUTH = "chatgpt_needs_oauth"

    def __str__(self) -> str:
        return str(self.value)
