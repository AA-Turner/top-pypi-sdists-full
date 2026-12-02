from enum import StrEnum


class AiDriverHealthDetailCode(StrEnum):
    HEALTH = "health"
    NO_CALLS = "no_calls"
    USAGE = "usage"

    def __str__(self) -> str:
        return str(self.value)
