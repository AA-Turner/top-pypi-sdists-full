from enum import StrEnum


class CommandKind(StrEnum):
    PROMPT = "prompt"
    SKILL = "skill"
    SYSTEM = "system"

    def __str__(self) -> str:
        return str(self.value)
