from enum import StrEnum


class AiMoveIntakeEdgeChoice(StrEnum):
    AUTO = "auto"
    OURS = "ours"
    THEIRS = "theirs"

    def __str__(self) -> str:
        return str(self.value)
