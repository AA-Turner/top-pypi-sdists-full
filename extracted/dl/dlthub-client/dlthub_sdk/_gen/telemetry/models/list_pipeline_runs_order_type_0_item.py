# Python internals
from enum import StrEnum


class ListPipelineRunsOrderType0Item(StrEnum):
    ASC = "asc"
    DESC = "desc"

    def __str__(self) -> str:
        return str(self.value)
