from enum import StrEnum


class SiteCleanerItemCat(StrEnum):
    DATABASE = "database"
    FILES = "files"
    LEFTOVERS = "leftovers"
    LOGS = "logs"
    PLUGINS = "plugins"
    THEMES = "themes"

    def __str__(self) -> str:
        return str(self.value)
