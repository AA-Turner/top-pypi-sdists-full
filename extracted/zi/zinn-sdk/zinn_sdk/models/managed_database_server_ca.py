from enum import StrEnum


class ManagedDatabaseServerCa(StrEnum):
    OPERATOR = "operator"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
