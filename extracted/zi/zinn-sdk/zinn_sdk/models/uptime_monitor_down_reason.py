from enum import StrEnum


class UptimeMonitorDownReason(StrEnum):
    BODY = "body"
    CONNECTION = "connection"
    DNS = "dns"
    HEARTBEAT = "heartbeat"
    RECORD = "record"
    STATUS = "status"
    TIMEOUT = "timeout"
    TLS = "tls"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
