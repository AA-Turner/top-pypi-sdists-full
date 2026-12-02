from enum import StrEnum


class OwnPluginUpdateStatusPluginsItemSource(StrEnum):
    CHANNEL = "channel"
    FREEMIUS = "freemius"

    def __str__(self) -> str:
        return str(self.value)
