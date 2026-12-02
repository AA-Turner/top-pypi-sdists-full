from enum import StrEnum


class AdminControlAiMoveBodyAction(StrEnum):
    CANCEL = "cancel"
    GO = "go"
    PAUSE = "pause"
    RELEASE = "release"
    RESUME = "resume"
    RETRY = "retry"
    TAKE_OVER = "take_over"

    def __str__(self) -> str:
        return str(self.value)
