from enum import StrEnum


class ProvisioningTaskKind(StrEnum):
    DELETE = "delete"
    MIGRATE = "migrate"
    PROVISION = "provision"
    RESTORE = "restore"
    SUSPEND = "suspend"

    def __str__(self) -> str:
        return str(self.value)
