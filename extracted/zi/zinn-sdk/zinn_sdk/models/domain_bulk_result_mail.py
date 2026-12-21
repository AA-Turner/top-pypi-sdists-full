from enum import StrEnum


class DomainBulkResultMail(StrEnum):
    NONE = "none"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
