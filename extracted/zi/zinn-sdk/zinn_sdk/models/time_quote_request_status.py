from enum import StrEnum


class TimeQuoteRequestStatus(StrEnum):
    NEW = "new"
    QUOTED = "quoted"

    def __str__(self) -> str:
        return str(self.value)
