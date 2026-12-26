from enum import StrEnum


class EmailMarketingContactFieldJobOp(StrEnum):
    REMOVE = "remove"
    RENAME = "rename"

    def __str__(self) -> str:
        return str(self.value)
