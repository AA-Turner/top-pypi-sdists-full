from enum import StrEnum


class McpConnectionKind(StrEnum):
    OAUTH = "oauth"
    TOKEN = "token"

    def __str__(self) -> str:
        return str(self.value)
