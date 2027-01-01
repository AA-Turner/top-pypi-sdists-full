from enum import StrEnum


class ConflictError(StrEnum):
    CONFLICT = "conflict"
    WORKSPACE_NOT_PROVISIONED = "workspace_not_provisioned"

    def __str__(self) -> str:
        return str(self.value)
