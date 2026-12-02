from enum import StrEnum


class ListAdminComputeServersSuspended(StrEnum):
    ALL = "all"
    FALSE = "false"
    TRUE = "true"

    def __str__(self) -> str:
        return str(self.value)
