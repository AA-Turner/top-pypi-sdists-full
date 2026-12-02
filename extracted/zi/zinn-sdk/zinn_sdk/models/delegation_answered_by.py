from enum import StrEnum


class DelegationAnsweredBy(StrEnum):
    NONE = "none"
    REGISTRY = "registry"
    RESOLVER = "resolver"

    def __str__(self) -> str:
        return str(self.value)
