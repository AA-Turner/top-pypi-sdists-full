from enum import StrEnum


class ComputeAddPanelStatusReasonType2Type1(StrEnum):
    ALREADY = "already"
    CLOUDLINUX = "cloudlinux"
    CLUSTER = "cluster"
    FAILED = "failed"
    IMAGE = "image"
    NOT_ACTIVE = "not_active"
    NOT_OFFERED = "not_offered"
    OTHER_PANEL = "other_panel"
    RANGE = "range"
    SMALL = "small"
    STANDING = "standing"
    STARTER = "starter"
    SUSPENDED = "suspended"
    WINDOWS = "windows"

    def __str__(self) -> str:
        return str(self.value)
