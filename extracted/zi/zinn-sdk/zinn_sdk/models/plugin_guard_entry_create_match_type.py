from enum import StrEnum


class PluginGuardEntryCreateMatchType(StrEnum):
    MARKER = "marker"
    MD5 = "md5"
    NAME = "name"
    SLUG = "slug"
    SLUG_PATTERN = "slug_pattern"

    def __str__(self) -> str:
        return str(self.value)
