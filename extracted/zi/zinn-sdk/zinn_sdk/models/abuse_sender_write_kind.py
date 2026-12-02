from enum import StrEnum


class AbuseSenderWriteKind(StrEnum):
    BLOCKLIST = "blocklist"
    CDN = "cdn"
    CERT = "cert"
    DNS = "dns"
    HOSTING = "hosting"
    OTHER = "other"
    REGISTRAR = "registrar"

    def __str__(self) -> str:
        return str(self.value)
