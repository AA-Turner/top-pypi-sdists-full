from enum import StrEnum


class SignupAcceptedStatus(StrEnum):
    EXISTS = "exists"
    READY = "ready"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
