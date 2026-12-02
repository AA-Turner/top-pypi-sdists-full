from enum import StrEnum


class PublicCheckoutRequestNewsSource(StrEnum):
    CHECKOUT = "checkout"
    SIGNUP = "signup"

    def __str__(self) -> str:
        return str(self.value)
