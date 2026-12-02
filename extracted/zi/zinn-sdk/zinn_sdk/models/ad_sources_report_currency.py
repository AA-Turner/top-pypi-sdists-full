from enum import StrEnum


class AdSourcesReportCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
