from enum import StrEnum


class MailDnsRecordsDnsHost(StrEnum):
    CLOUDFLARE = "cloudflare"
    OTHER = "other"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
