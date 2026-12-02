from enum import StrEnum


class PlatformSeoTargetState(StrEnum):
    INDEXED = "indexed"
    NEVER_CHECKED = "never_checked"
    NOT_INDEXED = "not_indexed"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
