from enum import StrEnum


class ListAffiliateSalesAs(StrEnum):
    CSV = "csv"

    def __str__(self) -> str:
        return str(self.value)
