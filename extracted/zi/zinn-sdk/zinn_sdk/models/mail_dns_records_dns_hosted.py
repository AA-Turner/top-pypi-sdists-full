from enum import StrEnum


class MailDnsRecordsDnsHosted(StrEnum):
    EXTERNAL = "external"
    OURS = "ours"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
