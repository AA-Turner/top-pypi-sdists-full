from enum import StrEnum

class RunByHandCode(StrEnum):
    NO_DISPATCH = "no_dispatch"
    PERMISSION = "permission"
    WORKFLOW_DISABLED = "workflow_disabled"

    def __str__(self) -> str:
        return str(self.value)
