from enum import StrEnum


class ApproveSeoConnectResponse200Status(StrEnum):
    APPROVED = "approved"

    def __str__(self) -> str:
        return str(self.value)
