from enum import StrEnum


class AiImageModelStatus(StrEnum):
    ACTIVE = "active"
    LEGACY = "legacy"
    RETIRED = "retired"
    UNTESTED = "untested"

    def __str__(self) -> str:
        return str(self.value)
