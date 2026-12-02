from enum import StrEnum


class WorkerIdentityStatus(StrEnum):
    ACTIVE = "active"
    DECOMMISSIONED = "decommissioned"
    DOWN = "down"
    DRAINING = "draining"
    PROVISIONING = "provisioning"

    def __str__(self) -> str:
        return str(self.value)
