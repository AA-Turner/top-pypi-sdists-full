from enum import StrEnum


class MailDnsRecordCheckStatus(StrEnum):
    DIFFERENT = "different"
    MISSING = "missing"
    OK = "ok"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
