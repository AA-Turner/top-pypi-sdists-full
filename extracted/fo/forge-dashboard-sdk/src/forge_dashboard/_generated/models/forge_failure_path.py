from enum import StrEnum

class ForgeFailurePath(StrEnum):
    DEADLINE = "deadline"
    ERROR = "error"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
