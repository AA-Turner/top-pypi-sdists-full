from enum import StrEnum


class ManagedDatabaseCreateEngine(StrEnum):
    MYSQL = "mysql"
    POSTGRES = "postgres"

    def __str__(self) -> str:
        return str(self.value)
