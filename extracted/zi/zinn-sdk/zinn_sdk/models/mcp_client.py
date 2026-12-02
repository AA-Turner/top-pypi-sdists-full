from enum import StrEnum


class McpClient(StrEnum):
    CHATGPT = "chatgpt"
    CLAUDE_CODE = "claude_code"
    CLAUDE_DESKTOP = "claude_desktop"
    CURSOR = "cursor"
    OTHER = "other"

    def __str__(self) -> str:
        return str(self.value)
