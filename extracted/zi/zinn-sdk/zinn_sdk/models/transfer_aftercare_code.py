from enum import StrEnum


class TransferAftercareCode(StrEnum):
    EXTENDED = "extended"
    NONE = "none"
    PREMIUM = "premium"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
