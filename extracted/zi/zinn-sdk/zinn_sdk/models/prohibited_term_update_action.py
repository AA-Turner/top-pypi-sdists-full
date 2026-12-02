from enum import StrEnum


class ProhibitedTermUpdateAction(StrEnum):
    BLOCK = "block"
    FLAG = "flag"

    def __str__(self) -> str:
        return str(self.value)
