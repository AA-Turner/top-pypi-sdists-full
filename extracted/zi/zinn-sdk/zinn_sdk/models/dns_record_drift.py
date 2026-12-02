from enum import StrEnum


class DnsRecordDrift(StrEnum):
    CHANGED = "changed"
    DELETED = "deleted"

    def __str__(self) -> str:
        return str(self.value)
