from enum import StrEnum


class ConversationDeltaType(StrEnum):
    REASONING = "reasoning"
    TEXT = "text"
    TOOL_INPUT = "tool.input"
    TOOL_RESULT = "tool.result"

    def __str__(self) -> str:
        return str(self.value)
