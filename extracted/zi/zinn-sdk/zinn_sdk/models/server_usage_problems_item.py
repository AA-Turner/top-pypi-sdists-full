from enum import StrEnum


class ServerUsageProblemsItem(StrEnum):
    CPU_WARN = "cpu_warn"
    DISK_CRITICAL = "disk_critical"
    DISK_WARN = "disk_warn"
    DISK_WATCH = "disk_watch"
    FULL_WITHIN_CRITICAL = "full_within_critical"
    FULL_WITHIN_WARN = "full_within_warn"
    INODES_CRITICAL = "inodes_critical"
    INODES_WARN = "inodes_warn"
    INODES_WATCH = "inodes_watch"
    LOAD_WARN = "load_warn"
    MEMORY_WARN = "memory_warn"
    NOT_REPORTING = "not_reporting"
    SITES_FULL = "sites_full"

    def __str__(self) -> str:
        return str(self.value)
