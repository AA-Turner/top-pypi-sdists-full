from enum import StrEnum


class WordPressUpdateState(StrEnum):
    COMPONENTS = "components"
    CORE = "core"
    CURRENT = "current"
    NOT_INSTALLED = "not_installed"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
