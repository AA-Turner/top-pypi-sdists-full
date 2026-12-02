from enum import StrEnum


class WordPressProbeErrorCode(StrEnum):
    DNS = "dns"
    REFUSED = "refused"
    TIMEOUT = "timeout"
    TLS = "tls"
    TRANSPORT = "transport"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
