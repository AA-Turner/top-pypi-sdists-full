from enum import StrEnum


class ResellerNameserverGlueType(StrEnum):
    A = "A"

    def __str__(self) -> str:
        return str(self.value)
