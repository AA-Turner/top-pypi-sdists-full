from enum import StrEnum


class AdminCustomerDeadMailboxReason(StrEnum):
    BOUNCED = "bounced"
    COMPLAINED = "complained"

    def __str__(self) -> str:
        return str(self.value)
