from enum import StrEnum


class PublicCheckoutResultNext(StrEnum):
    DONE = "done"
    PAYMENT = "payment"

    def __str__(self) -> str:
        return str(self.value)
