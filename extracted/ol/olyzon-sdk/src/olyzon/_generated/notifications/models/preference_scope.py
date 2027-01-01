from enum import StrEnum


class PreferenceScope(StrEnum):
    ALL = "all"
    CATEGORY = "category"
    TYPE = "type"

    def __str__(self) -> str:
        return str(self.value)
