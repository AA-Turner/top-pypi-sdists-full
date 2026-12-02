from enum import StrEnum


class RegistrantEmailVerificationState(StrEnum):
    PENDING = "pending"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
