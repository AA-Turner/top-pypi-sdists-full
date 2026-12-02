from enum import StrEnum


class QuoteRequestInputKind(StrEnum):
    CONTACT = "contact"
    QUOTE = "quote"

    def __str__(self) -> str:
        return str(self.value)
