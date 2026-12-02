from enum import StrEnum


class AdsStockProductState(StrEnum):
    HOLDING = "holding"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)
