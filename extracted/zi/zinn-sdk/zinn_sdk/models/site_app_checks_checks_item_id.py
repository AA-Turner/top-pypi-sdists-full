from enum import StrEnum


class SiteAppChecksChecksItemId(StrEnum):
    CONFIG_NOT_WORLD_READABLE = "config_not_world_readable"
    DATABASE = "database"
    DEBUG_OFF = "debug_off"
    INSTALLER_REMOVED = "installer_removed"
    UPDATE_SCRIPT_LOCKED = "update_script_locked"
    VERSION = "version"

    def __str__(self) -> str:
        return str(self.value)
