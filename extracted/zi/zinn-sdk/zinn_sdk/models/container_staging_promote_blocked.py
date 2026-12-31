from enum import StrEnum


class ContainerStagingPromoteBlocked(StrEnum):
    STAGING_NOT_RUNNING = "staging_not_running"
    STAGING_PUBLIC_SETTINGS = "staging_public_settings"
    STAGING_SAME_VERSION = "staging_same_version"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
