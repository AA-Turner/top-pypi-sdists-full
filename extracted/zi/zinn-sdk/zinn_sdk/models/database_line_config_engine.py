from enum import StrEnum


class DatabaseLineConfigEngine(StrEnum):
    MYSQL = "mysql"
    POSTGRES = "postgres"

    def __str__(self) -> str:
        return str(self.value)
