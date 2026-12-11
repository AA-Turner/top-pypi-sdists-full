from enum import StrEnum


class BulkInstalledPluginsRequestOperation(StrEnum):
    PLUGIN_ACTIVATE = "plugin_activate"
    PLUGIN_DEACTIVATE = "plugin_deactivate"
    PLUGIN_REMOVE = "plugin_remove"
    PLUGIN_UPDATE = "plugin_update"
    THEME_UPDATE = "theme_update"

    def __str__(self) -> str:
        return str(self.value)
