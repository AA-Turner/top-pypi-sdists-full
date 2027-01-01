from enum import StrEnum

class ForgeHealthStartingReason(StrEnum):
    RECONNECT = "reconnect"
    SERVER_START = "server_start"

    def __str__(self) -> str:
        return str(self.value)
