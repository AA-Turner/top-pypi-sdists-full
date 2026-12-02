from enum import StrEnum


class DelegationState(StrEnum):
    DELEGATED = "delegated"
    EXTERNAL = "external"
    NOT_DELEGATED = "not_delegated"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
