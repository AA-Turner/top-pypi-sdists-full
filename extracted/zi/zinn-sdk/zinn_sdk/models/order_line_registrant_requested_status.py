from enum import StrEnum


class OrderLineRegistrantRequestedStatus(StrEnum):
    CONFIRMATION_SENT = "confirmation_sent"

    def __str__(self) -> str:
        return str(self.value)
