from enum import StrEnum


class ManagedHostRestorePoint(StrEnum):
    BTRFS_SNAPSHOT = "btrfs_snapshot"
    DNF_HISTORY = "dnf_history"
    HCLOUD_IMAGE = "hcloud_image"
    IMAGE_TAG = "image_tag"
    LVM_SNAPSHOT = "lvm_snapshot"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
