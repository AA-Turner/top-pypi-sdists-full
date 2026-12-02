from enum import StrEnum


class PluginAiCompleteResultCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
