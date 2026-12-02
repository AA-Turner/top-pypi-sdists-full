from enum import StrEnum


class ListAdminComputeServersComp(StrEnum):
    COMPED = "comped"
    DUE = "due"

    def __str__(self) -> str:
        return str(self.value)
