from enum import StrEnum


class AiFunding(StrEnum):
    BYO = "byo"
    CREDITS = "credits"
    INCLUDED = "included"

    def __str__(self) -> str:
        return str(self.value)
