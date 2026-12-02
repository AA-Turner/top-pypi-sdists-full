from enum import StrEnum


class SiteWordPressStagingOperationKind(StrEnum):
    CREATE = "create"
    DELETE = "delete"
    PUBLISH = "publish"
    REINSTALL = "reinstall"

    def __str__(self) -> str:
        return str(self.value)
