from enum import StrEnum


class SupportAgentOverviewScope(StrEnum):
    ALL = "all"
    CANARY = "canary"

    def __str__(self) -> str:
        return str(self.value)
