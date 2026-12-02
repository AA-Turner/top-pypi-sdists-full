from enum import StrEnum


class AiDriverHealthRole(StrEnum):
    FALLBACK = "fallback"
    PRIMARY = "primary"

    def __str__(self) -> str:
        return str(self.value)
