from enum import StrEnum


class DnsPresetRowAction(StrEnum):
    ADD = "add"
    BLOCKED = "blocked"
    CONFLICT = "conflict"
    UNCHANGED = "unchanged"

    def __str__(self) -> str:
        return str(self.value)
