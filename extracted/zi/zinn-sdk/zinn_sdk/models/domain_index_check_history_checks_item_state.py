from enum import StrEnum


class DomainIndexCheckHistoryChecksItemState(StrEnum):
    INDEXED = "indexed"
    NOT_INDEXED = "not_indexed"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
