from enum import StrEnum


class EgressProxyScheme(StrEnum):
    HTTP = "http"
    HTTPS = "https"
    SOCKS5 = "socks5"

    def __str__(self) -> str:
        return str(self.value)
