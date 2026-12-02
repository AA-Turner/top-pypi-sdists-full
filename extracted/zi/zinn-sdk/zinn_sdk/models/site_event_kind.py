from enum import StrEnum


class SiteEventKind(StrEnum):
    DEPLOY = "deploy"
    PHP_VERSION_CHANGED = "php_version_changed"
    PLUGIN_ACTIVATED = "plugin_activated"
    PLUGIN_DEACTIVATED = "plugin_deactivated"
    PLUGIN_UPDATED = "plugin_updated"
    THEME_SWITCHED = "theme_switched"
    THEME_UPDATED = "theme_updated"
    WP_CORE_UPDATE = "wp_core_update"

    def __str__(self) -> str:
        return str(self.value)
