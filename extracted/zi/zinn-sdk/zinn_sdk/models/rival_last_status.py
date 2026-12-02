from enum import StrEnum


class RivalLastStatus(StrEnum):
    CLOSED = "closed"
    FAILING = "failing"
    NEVER = "never"
    NOT_FOUND = "not_found"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
