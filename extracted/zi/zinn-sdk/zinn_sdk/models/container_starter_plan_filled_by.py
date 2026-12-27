from enum import StrEnum


class ContainerStarterPlanFilledBy(StrEnum):
    AI = "ai"
    NO_AI = "no_ai"
    UNAVAILABLE = "unavailable"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
