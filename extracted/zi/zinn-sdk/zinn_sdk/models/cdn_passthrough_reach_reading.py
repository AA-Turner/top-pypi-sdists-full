from enum import StrEnum


class CdnPassthroughReachReading(StrEnum):
    ERROR = "error"
    NO_ANSWER = "no_answer"
    PRIVATE_ADDRESS = "private_address"
    SERVES = "serves"

    def __str__(self) -> str:
        return str(self.value)
