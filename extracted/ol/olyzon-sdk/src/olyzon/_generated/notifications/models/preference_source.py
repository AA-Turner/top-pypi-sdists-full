from enum import StrEnum


class PreferenceSource(StrEnum):
    ALL = "all"
    CATALOG = "catalog"
    CATEGORY = "category"
    TYPE = "type"
    WORKSPACE = "workspace"

    def __str__(self) -> str:
        return str(self.value)
