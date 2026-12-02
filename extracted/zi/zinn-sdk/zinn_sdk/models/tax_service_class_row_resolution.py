from enum import StrEnum


class TaxServiceClassRowResolution(StrEnum):
    EXPLICIT = "explicit"
    INHERITS = "inherits"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
