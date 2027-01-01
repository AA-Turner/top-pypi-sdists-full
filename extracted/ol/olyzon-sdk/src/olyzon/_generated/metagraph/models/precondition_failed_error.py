from enum import StrEnum


class PreconditionFailedError(StrEnum):
    PRECONDITION_FAILED = "precondition_failed"
    SCHEMA_CHANGED = "schema_changed"

    def __str__(self) -> str:
        return str(self.value)
