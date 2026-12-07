from enum import StrEnum


class RevertSiteWordPressHardeningCheck(StrEnum):
    AUTHOR_SCANS_BLOCKED = "author_scans_blocked"
    BOT_PROTECTION = "bot_protection"
    DEBUG_OFF = "debug_off"
    FILE_EDITOR_DISABLED = "file_editor_disabled"
    FORCE_SSL_ADMIN = "force_ssl_admin"
    INFO_FILES_BLOCKED = "info_files_blocked"
    PINGBACKS_OFF = "pingbacks_off"
    XMLRPC_BLOCKED = "xmlrpc_blocked"

    def __str__(self) -> str:
        return str(self.value)
