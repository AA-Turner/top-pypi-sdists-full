from enum import StrEnum


class SiteReputationState(StrEnum):
    CANNOT_CHECK = "cannot_check"
    CLEAN = "clean"
    LISTED = "listed"
    NOT_CHECKED = "not_checked"

    def __str__(self) -> str:
        return str(self.value)
