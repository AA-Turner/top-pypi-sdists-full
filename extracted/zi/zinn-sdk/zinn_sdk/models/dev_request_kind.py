from enum import StrEnum


class DevRequestKind(StrEnum):
    BUG_FIX = "bug_fix"
    ERROR = "error"
    PLUGIN = "plugin"
    SMALL_TWEAK = "small_tweak"
    THEME_CODE = "theme_code"
    VERSION_BREAKAGE = "version_breakage"

    def __str__(self) -> str:
        return str(self.value)
