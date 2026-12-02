from enum import StrEnum


class DelegationDnsActionsItemReason(StrEnum):
    WWW_MISSING = "www_missing"

    def __str__(self) -> str:
        return str(self.value)
