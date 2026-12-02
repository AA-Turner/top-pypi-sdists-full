from enum import StrEnum


class PluginAiCompleteResultFunding(StrEnum):
    BYO = "byo"
    CREDITS = "credits"

    def __str__(self) -> str:
        return str(self.value)
