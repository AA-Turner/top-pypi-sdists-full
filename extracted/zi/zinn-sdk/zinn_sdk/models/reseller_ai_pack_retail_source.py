from enum import StrEnum


class ResellerAiPackRetailSource(StrEnum):
    DEFAULT = "default"
    PRICE_LIST = "price_list"

    def __str__(self) -> str:
        return str(self.value)
