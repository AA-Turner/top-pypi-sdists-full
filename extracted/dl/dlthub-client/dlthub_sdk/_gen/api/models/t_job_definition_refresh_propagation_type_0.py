# Python internals
from enum import StrEnum


class TJobDefinitionRefreshPropagationType0(StrEnum):
    ALWAYS = "always"
    AUTO = "auto"
    BLOCK = "block"

    def __str__(self) -> str:
        return str(self.value)
