from enum import StrEnum


class SiteDomainPointingSetOwnDnsType0DnsHost(StrEnum):
    CLOUDFLARE = "cloudflare"
    OTHER = "other"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
