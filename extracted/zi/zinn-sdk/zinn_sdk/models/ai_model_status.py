from enum import StrEnum


class AiModelStatus(StrEnum):
    DISCOVERED = "discovered"
    FAILED = "failed"
    VERIFIED = "verified"
    WITHDRAWN = "withdrawn"

    def __str__(self) -> str:
        return str(self.value)
