from enum import StrEnum


class DisconnectConnectedServerResponse409ErrorCode(StrEnum):
    LIVE_SITES_ON_SERVER = "live_sites_on_server"

    def __str__(self) -> str:
        return str(self.value)
