from enum import StrEnum


class DelegationMailMismatchType1Kind(StrEnum):
    RECEIVING = "receiving"
    SENDING = "sending"

    def __str__(self) -> str:
        return str(self.value)
