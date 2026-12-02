from enum import StrEnum


class ExtraPurchaseCreateTerm(StrEnum):
    ANNUAL = "annual"
    MONTHLY = "monthly"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
