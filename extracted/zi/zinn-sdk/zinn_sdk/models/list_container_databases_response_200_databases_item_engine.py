from enum import StrEnum


class ListContainerDatabasesResponse200DatabasesItemEngine(StrEnum):
    MYSQL = "mysql"
    POSTGRES = "postgres"
    VALKEY = "valkey"

    def __str__(self) -> str:
        return str(self.value)
