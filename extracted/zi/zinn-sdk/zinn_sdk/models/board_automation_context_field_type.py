from enum import StrEnum


class BoardAutomationContextFieldType(StrEnum):
    BOOL = "bool"
    DATETIME = "datetime"
    ENUM = "enum"
    INT = "int"
    STRING = "string"
    UUID = "uuid"

    def __str__(self) -> str:
        return str(self.value)
