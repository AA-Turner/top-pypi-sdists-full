from enum import StrEnum


class DelegationDnsActionsItemType(StrEnum):
    CNAME = "CNAME"

    def __str__(self) -> str:
        return str(self.value)
