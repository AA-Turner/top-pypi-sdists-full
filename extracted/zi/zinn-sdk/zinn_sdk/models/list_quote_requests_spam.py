from enum import StrEnum


class ListQuoteRequestsSpam(StrEnum):
    VALUE_0 = "1"
    VALUE_1 = "0"

    def __str__(self) -> str:
        return str(self.value)
