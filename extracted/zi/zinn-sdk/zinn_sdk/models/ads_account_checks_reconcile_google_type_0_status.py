from enum import StrEnum


class AdsAccountChecksReconcileGoogleType0Status(StrEnum):
    GAP = "gap"
    OK = "ok"
    TOO_FEW = "too_few"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
