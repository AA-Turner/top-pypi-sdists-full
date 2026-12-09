from enum import StrEnum


class ColdLeadAutopilotCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
