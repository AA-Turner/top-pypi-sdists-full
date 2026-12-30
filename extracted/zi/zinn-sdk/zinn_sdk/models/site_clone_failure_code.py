from enum import StrEnum


class SiteCloneFailureCode(StrEnum):
    APP_COPY_UNAVAILABLE = "app_copy_unavailable"
    COPY_NOT_MADE = "copy_not_made"
    DATABASE_NOT_SEPARATE = "database_not_separate"
    NOT_COMPATIBLE = "not_compatible"
    TARGET_NOT_BUILT = "target_not_built"
    UNKNOWN = "unknown"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
