from enum import StrEnum


class MigrationDnsRecordDisposition(StrEnum):
    MIGRATABLE = "migratable"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
