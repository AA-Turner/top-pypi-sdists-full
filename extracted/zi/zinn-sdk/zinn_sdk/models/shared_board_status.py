from enum import StrEnum


class SharedBoardStatus(StrEnum):
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
