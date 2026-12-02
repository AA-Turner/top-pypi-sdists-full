from enum import StrEnum


class AdsBriefNetworkState(StrEnum):
    COMING_SOON = "coming_soon"
    CONNECT = "connect"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
