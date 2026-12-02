from enum import StrEnum


class ClientWalletTopUpStatus(StrEnum):
    CAPTURED = "captured"
    FAILED = "failed"
    PENDING = "pending"
    REQUIRES_ACTION = "requires_action"

    def __str__(self) -> str:
        return str(self.value)
