from enum import StrEnum


class ManagedDatabaseCaCertificateServerCa(StrEnum):
    OPERATOR = "operator"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
