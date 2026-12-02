from enum import StrEnum


class PublicWhoisAnswerState(StrEnum):
    NOT_REGISTERED = "not_registered"
    REGISTERED = "registered"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
