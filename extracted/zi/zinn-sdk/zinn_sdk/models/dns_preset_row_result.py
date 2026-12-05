from enum import StrEnum


class DnsPresetRowResult(StrEnum):
    APPLIED = "applied"
    FAILED = "failed"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
