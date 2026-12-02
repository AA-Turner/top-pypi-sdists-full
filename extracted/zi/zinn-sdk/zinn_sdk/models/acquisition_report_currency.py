from enum import StrEnum


class AcquisitionReportCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
