from enum import StrEnum


class SiteWordPressUpdatePolicyDriftItem(StrEnum):
    CORE = "core"
    PLUGINS = "plugins"
    THEMES = "themes"

    def __str__(self) -> str:
        return str(self.value)
