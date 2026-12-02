from enum import StrEnum


class AdminComputeServerManagementState(StrEnum):
    ENROLLING = "enrolling"
    FAILED = "failed"
    MANAGED = "managed"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
