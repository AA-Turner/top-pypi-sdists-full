from enum import StrEnum


class DeployTrigger(StrEnum):
    MANUAL = "manual"
    PROVISION = "provision"
    PUSH = "push"
    ROLLBACK = "rollback"

    def __str__(self) -> str:
        return str(self.value)
