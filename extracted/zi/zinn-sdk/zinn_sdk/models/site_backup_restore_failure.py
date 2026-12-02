from enum import StrEnum


class SiteBackupRestoreFailure(StrEnum):
    ARCHIVE_UNAVAILABLE = "archive_unavailable"
    DISK_FULL = "disk_full"
    FILES_PERMISSION = "files_permission"
    REFUSED = "refused"
    TIMED_OUT = "timed_out"
    UNKNOWN = "unknown"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
