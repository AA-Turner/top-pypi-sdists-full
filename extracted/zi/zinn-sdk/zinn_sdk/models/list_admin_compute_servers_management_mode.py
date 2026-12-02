from enum import StrEnum


class ListAdminComputeServersManagementMode(StrEnum):
    SELF_MANAGED = "self_managed"
    ZINN_MANAGED = "zinn_managed"
    ZINN_MANAGED_PAUSED = "zinn_managed_paused"
    ZINN_WATCH = "zinn_watch"
    ZINN_WATCH_PAUSED = "zinn_watch_paused"

    def __str__(self) -> str:
        return str(self.value)
