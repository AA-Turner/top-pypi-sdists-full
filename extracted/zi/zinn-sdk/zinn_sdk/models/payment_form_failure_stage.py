from enum import StrEnum


class PaymentFormFailureStage(StrEnum):
    CONFIRM = "confirm"
    LOAD = "load"
    MOUNT = "mount"

    def __str__(self) -> str:
        return str(self.value)
