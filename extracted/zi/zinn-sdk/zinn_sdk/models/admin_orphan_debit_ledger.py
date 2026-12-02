from enum import StrEnum


class AdminOrphanDebitLedger(StrEnum):
    ACCOUNT_CREDIT = "account_credit"
    CLIENT_FLOAT = "client_float"

    def __str__(self) -> str:
        return str(self.value)
