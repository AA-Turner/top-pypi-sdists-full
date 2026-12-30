from enum import StrEnum


class DevRequestKind(StrEnum):
    BUG_FIX = "bug_fix"
    ERROR = "error"
    NEW_BUILD = "new_build"
    PLUGIN = "plugin"
    SMALL_TWEAK = "small_tweak"
    THEME_CODE = "theme_code"
    VERSION_BREAKAGE = "version_breakage"

    def __str__(self) -> str:
        return str(self.value)
