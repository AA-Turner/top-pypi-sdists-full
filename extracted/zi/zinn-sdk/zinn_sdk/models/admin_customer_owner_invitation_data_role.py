from enum import StrEnum


class AdminCustomerOwnerInvitationDataRole(StrEnum):
    OWNER = "owner"

    def __str__(self) -> str:
        return str(self.value)
