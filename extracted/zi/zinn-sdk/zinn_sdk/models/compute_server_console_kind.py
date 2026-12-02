from enum import StrEnum


class ComputeServerConsoleKind(StrEnum):
    URL = "url"
    VNC = "vnc"
    WSS = "wss"

    def __str__(self) -> str:
        return str(self.value)
