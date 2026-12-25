from enum import Enum


class TryCatchType(str, Enum):
    TRYCATCH = "trycatch"

    def __str__(self) -> str:
        return str(self.value)
