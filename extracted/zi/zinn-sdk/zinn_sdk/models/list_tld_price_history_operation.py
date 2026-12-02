from enum import StrEnum


class ListTldPriceHistoryOperation(StrEnum):
    LOCAL_PRESENCE = "local_presence"
    PRIVACY = "privacy"
    REGISTER = "register"
    RENEW = "renew"
    RESTORE = "restore"
    TRANSFER = "transfer"

    def __str__(self) -> str:
        return str(self.value)
