# Python internals
from enum import StrEnum


class PrincipalKind(StrEnum):
    HUMAN = "human"
    MANAGED = "managed"
    SERVICE_ACCOUNT = "service_account"

    def __str__(self) -> str:
        return str(self.value)
