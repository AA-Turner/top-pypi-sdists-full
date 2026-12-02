from enum import StrEnum


class FixSiteWordPressHardeningCheck(StrEnum):
    DEBUG_OFF = "debug_off"
    FILE_EDITOR_DISABLED = "file_editor_disabled"
    FORCE_SSL_ADMIN = "force_ssl_admin"
    SALTS_UNIQUE = "salts_unique"

    def __str__(self) -> str:
        return str(self.value)
