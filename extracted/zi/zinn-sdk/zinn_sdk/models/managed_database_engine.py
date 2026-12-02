from enum import StrEnum


class ManagedDatabaseEngine(StrEnum):
    MYSQL = "mysql"
    POSTGRES = "postgres"

    def __str__(self) -> str:
        return str(self.value)
