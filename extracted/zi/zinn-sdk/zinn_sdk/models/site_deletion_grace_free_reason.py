from enum import StrEnum


class SiteDeletionGraceFreeReason(StrEnum):
    INTERNAL = "internal"
    NEVER_PROVISIONED = "never_provisioned"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
