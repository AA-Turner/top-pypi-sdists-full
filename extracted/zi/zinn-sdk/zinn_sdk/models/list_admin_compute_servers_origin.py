from enum import StrEnum


class ListAdminComputeServersOrigin(StrEnum):
    BUILT = "built"
    CONNECTED = "connected"

    def __str__(self) -> str:
        return str(self.value)
