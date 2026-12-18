from enum import StrEnum


class ChatFileState(StrEnum):
    CHECKING = "checking"
    HELD = "held"
    READY = "ready"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)
