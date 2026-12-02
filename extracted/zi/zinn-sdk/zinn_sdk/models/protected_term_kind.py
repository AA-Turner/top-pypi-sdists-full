from enum import StrEnum


class ProtectedTermKind(StrEnum):
    BRAND = "brand"
    LOANWORD = "loanword"

    def __str__(self) -> str:
        return str(self.value)
