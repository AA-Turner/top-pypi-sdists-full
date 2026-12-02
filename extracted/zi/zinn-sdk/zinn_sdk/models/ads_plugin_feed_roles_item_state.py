from enum import StrEnum


class AdsPluginFeedRolesItemState(StrEnum):
    DECLINED = "declined"
    KEPT_YOURS = "kept_yours"
    MAPPED = "mapped"
    MISSING = "missing"
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)
