from enum import StrEnum


class SharedBoardExpiredStatus(StrEnum):
    EXPIRED = "expired"

    def __str__(self) -> str:
        return str(self.value)
