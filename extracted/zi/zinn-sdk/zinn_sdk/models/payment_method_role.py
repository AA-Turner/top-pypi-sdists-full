from enum import StrEnum


class PaymentMethodRole(StrEnum):
    BACKUP = "backup"
    PRIMARY = "primary"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
