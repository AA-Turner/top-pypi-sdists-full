from enum import StrEnum


class FleetLastApplyAction(StrEnum):
    UPDATE_APPLY = "update_apply"
    UPDATE_APPLY_OS = "update_apply_os"
    UPDATE_APPLY_OS_PROTECTED = "update_apply_os_protected"

    def __str__(self) -> str:
        return str(self.value)
