from enum import StrEnum


class AiMoveMailFollowsSwitch(StrEnum):
    COPIED = "copied"
    NOT_COPIED = "not_copied"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
