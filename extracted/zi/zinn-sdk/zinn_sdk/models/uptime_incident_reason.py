from enum import StrEnum


class UptimeIncidentReason(StrEnum):
    BODY = "body"
    CONNECTION = "connection"
    DNS = "dns"
    STATUS = "status"
    TIMEOUT = "timeout"
    TLS = "tls"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
