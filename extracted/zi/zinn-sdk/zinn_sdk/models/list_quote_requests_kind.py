from enum import StrEnum


class ListQuoteRequestsKind(StrEnum):
    CONTACT = "contact"
    QUOTE = "quote"

    def __str__(self) -> str:
        return str(self.value)
