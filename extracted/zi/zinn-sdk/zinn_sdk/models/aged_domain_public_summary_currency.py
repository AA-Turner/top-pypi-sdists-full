from enum import StrEnum


class AgedDomainPublicSummaryCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
