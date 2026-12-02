from enum import StrEnum


class SiteEventSource(StrEnum):
    AGENT = "agent"
    ENGINE = "engine"
    WP_PLUGIN = "wp_plugin"

    def __str__(self) -> str:
        return str(self.value)
