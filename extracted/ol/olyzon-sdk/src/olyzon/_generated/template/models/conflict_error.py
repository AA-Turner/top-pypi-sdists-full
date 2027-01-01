from enum import StrEnum


class ConflictError(StrEnum):
    NOT_PROVISIONED = "not_provisioned"

    def __str__(self) -> str:
        return str(self.value)
