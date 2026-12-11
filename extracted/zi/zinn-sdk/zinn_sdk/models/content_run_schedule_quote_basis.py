from enum import StrEnum


class ContentRunScheduleQuoteBasis(StrEnum):
    HISTORY = "history"
    OWN_KEY = "own_key"
    PRICE_LIST = "price_list"

    def __str__(self) -> str:
        return str(self.value)
