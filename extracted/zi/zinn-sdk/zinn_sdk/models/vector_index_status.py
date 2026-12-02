from enum import StrEnum


class VectorIndexStatus(StrEnum):
    DELETING = "deleting"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
