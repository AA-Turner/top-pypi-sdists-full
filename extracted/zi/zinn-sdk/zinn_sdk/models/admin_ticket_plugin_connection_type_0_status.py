from enum import StrEnum


class AdminTicketPluginConnectionType0Status(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)
