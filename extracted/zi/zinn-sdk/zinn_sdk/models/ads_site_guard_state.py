from enum import StrEnum


class AdsSiteGuardState(StrEnum):
    HOLDING = "holding"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)
