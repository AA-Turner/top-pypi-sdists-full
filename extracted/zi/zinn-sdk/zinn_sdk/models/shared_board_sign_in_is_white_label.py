from enum import StrEnum


class SharedBoardSignInIsWhiteLabel(StrEnum):
    FALSE = "false"
    TRUE = "true"

    def __str__(self) -> str:
        return str(self.value)
