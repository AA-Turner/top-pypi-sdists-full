from enum import StrEnum


class SignupProductFreeQuotaType1Unit(StrEnum):
    MONITORS = "monitors"

    def __str__(self) -> str:
        return str(self.value)
