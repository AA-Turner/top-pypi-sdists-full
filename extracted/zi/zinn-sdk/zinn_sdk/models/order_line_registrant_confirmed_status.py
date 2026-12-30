from enum import StrEnum


class OrderLineRegistrantConfirmedStatus(StrEnum):
    QUEUED = "queued"
    RETRYING = "retrying"

    def __str__(self) -> str:
        return str(self.value)
