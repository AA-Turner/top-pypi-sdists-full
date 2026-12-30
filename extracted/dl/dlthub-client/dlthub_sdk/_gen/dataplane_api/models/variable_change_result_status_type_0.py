# Python internals
from enum import StrEnum


class VariableChangeResultStatusType0(StrEnum):
    NOT_FOUND = "not_found"
    REMOVED = "removed"
    UPSERTED = "upserted"

    def __str__(self) -> str:
        return str(self.value)
