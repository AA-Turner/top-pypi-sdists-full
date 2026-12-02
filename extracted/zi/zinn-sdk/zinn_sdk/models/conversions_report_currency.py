from enum import StrEnum


class ConversionsReportCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
