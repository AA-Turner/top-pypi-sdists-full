from enum import StrEnum


class SubmitStoreFormResponse202Result(StrEnum):
    CLOSED = "closed"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
