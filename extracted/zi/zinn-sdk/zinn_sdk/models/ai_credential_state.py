from enum import StrEnum


class AiCredentialState(StrEnum):
    BROKEN = "broken"
    UNTESTED = "untested"
    WORKING = "working"

    def __str__(self) -> str:
        return str(self.value)
