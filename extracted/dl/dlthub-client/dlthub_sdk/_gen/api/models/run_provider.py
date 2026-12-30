# Python internals
from enum import StrEnum


class RunProvider(StrEnum):
    DLTHUB = "dlthub"
    LOCAL = "local"
    MODAL = "modal"

    def __str__(self) -> str:
        return str(self.value)
