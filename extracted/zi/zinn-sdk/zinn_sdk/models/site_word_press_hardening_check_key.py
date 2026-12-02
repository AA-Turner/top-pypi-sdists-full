from enum import StrEnum


class SiteWordPressHardeningCheckKey(StrEnum):
    DEBUG_OFF = "debug_off"
    FILE_EDITOR_DISABLED = "file_editor_disabled"
    FORCE_SSL_ADMIN = "force_ssl_admin"
    HTTPS_SITE_URL = "https_site_url"
    NO_ADMIN_USERNAME = "no_admin_username"
    SALTS_UNIQUE = "salts_unique"
    XMLRPC_BLOCKED = "xmlrpc_blocked"

    def __str__(self) -> str:
        return str(self.value)
