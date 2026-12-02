from enum import StrEnum


class SiteApplicationReinstallModesItemReasonType2Type1(StrEnum):
    KEEP_DATABASE_UNSUPPORTED = "keep_database_unsupported"

    def __str__(self) -> str:
        return str(self.value)
