from enum import StrEnum


class FinishSeoGoogleResponse200Status(StrEnum):
    ACTIVE = "active"

    def __str__(self) -> str:
        return str(self.value)
