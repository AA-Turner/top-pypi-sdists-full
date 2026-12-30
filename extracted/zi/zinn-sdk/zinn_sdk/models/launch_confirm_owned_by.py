from enum import StrEnum


class LaunchConfirmOwnedBy(StrEnum):
    CLIENT = "client"
    SELF = "self"

    def __str__(self) -> str:
        return str(self.value)
