from enum import StrEnum


class IdeAssistAskAction(StrEnum):
    ASK = "ask"
    COMPLETE = "complete"
    EXPLAIN = "explain"
    FIX = "fix"
    GENERATE = "generate"
    REFACTOR = "refactor"

    def __str__(self) -> str:
        return str(self.value)
