from enum import StrEnum


class TicketContextType0Product(StrEnum):
    ZINN_ADS = "zinn_ads"

    def __str__(self) -> str:
        return str(self.value)
