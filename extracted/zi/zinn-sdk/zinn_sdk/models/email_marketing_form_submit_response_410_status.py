from enum import StrEnum


class EmailMarketingFormSubmitResponse410Status(StrEnum):
    CLOSED = "closed"

    def __str__(self) -> str:
        return str(self.value)
