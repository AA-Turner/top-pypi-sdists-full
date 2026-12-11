from enum import StrEnum


class OrgLogForwardingTransportType3Type1(StrEnum):
    HTTPS = "https"
    SYSLOG = "syslog"

    def __str__(self) -> str:
        return str(self.value)
