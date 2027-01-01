from enum import StrEnum


class PushIfInactiveModeMode(StrEnum):
    PUSH_IF_INACTIVE = "push-if-inactive"

    def __str__(self) -> str:
        return str(self.value)
