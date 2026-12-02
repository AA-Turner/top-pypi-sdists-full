from enum import StrEnum


class AdsHistoryImportRevenueSource(StrEnum):
    CSV = "csv"
    FIRST_PARTY = "first_party"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
