from enum import StrEnum


class GetSiteChatAgentAbsent(StrEnum):
    NO_CONTENT = "no_content"

    def __str__(self) -> str:
        return str(self.value)
