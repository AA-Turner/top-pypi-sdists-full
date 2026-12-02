from enum import StrEnum


class SignupAcceptedStatus(StrEnum):
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
