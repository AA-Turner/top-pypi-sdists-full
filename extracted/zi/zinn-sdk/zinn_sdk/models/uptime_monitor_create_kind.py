from enum import StrEnum


class UptimeMonitorCreateKind(StrEnum):
    DNS = "dns"
    HTTP = "http"
    PORT = "port"

    def __str__(self) -> str:
        return str(self.value)
