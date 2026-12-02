from enum import StrEnum


class DenySeoConnectResponse200Status(StrEnum):
    DENIED = "denied"

    def __str__(self) -> str:
        return str(self.value)
