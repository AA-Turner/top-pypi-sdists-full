from enum import StrEnum


class ListAdminComputeTrafficPacksStatus(StrEnum):
    ACTIVE = "active"
    PENDING = "pending"
    VOID = "void"

    def __str__(self) -> str:
        return str(self.value)
