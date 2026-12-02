from enum import StrEnum


class MailRoutingDnsAuthority(StrEnum):
    CLOUDFLARE = "cloudflare"
    OTHER = "other"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
