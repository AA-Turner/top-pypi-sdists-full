from enum import StrEnum


class SeoClientDetailMessagesItemFrom(StrEnum):
    CLIENT = "client"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
