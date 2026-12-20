from enum import StrEnum


class UptimeMonitorKind(StrEnum):
    DNS = "dns"
    HEARTBEAT = "heartbeat"
    HTTP = "http"
    PORT = "port"

    def __str__(self) -> str:
        return str(self.value)
