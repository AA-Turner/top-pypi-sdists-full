from enum import StrEnum


class ComputeAddOnAssignmentKind(StrEnum):
    LICENCE_AUTOMATED = "licence_automated"
    LICENCE_POOLED = "licence_pooled"
    NONE = "none"
    SERVICE = "service"

    def __str__(self) -> str:
        return str(self.value)
