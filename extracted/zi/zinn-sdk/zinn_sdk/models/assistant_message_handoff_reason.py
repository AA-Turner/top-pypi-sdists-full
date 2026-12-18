from enum import StrEnum


class AssistantMessageHandoffReason(StrEnum):
    CANNOT_ANSWER = "cannot_answer"
    UNSOURCED = "unsourced"
    UNVERIFIED_SCREEN = "unverified_screen"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
