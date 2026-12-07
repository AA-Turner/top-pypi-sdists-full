from enum import StrEnum


class SiteWordPressHardeningCheckKey(StrEnum):
    AUTHOR_SCANS_BLOCKED = "author_scans_blocked"
    BOT_PROTECTION = "bot_protection"
    DEBUG_OFF = "debug_off"
    DIRECTORY_BROWSING_OFF = "directory_browsing_off"
    FILE_EDITOR_DISABLED = "file_editor_disabled"
    FORCE_SSL_ADMIN = "force_ssl_admin"
    HTTPS_SITE_URL = "https_site_url"
    INFO_FILES_BLOCKED = "info_files_blocked"
    NO_ADMIN_USERNAME = "no_admin_username"
    PHP_IN_UPLOADS_BLOCKED = "php_in_uploads_blocked"
    PHP_IN_WP_INCLUDES_BLOCKED = "php_in_wp_includes_blocked"
    PINGBACKS_OFF = "pingbacks_off"
    SALTS_UNIQUE = "salts_unique"
    SENSITIVE_FILES_BLOCKED = "sensitive_files_blocked"
    TABLE_PREFIX_CUSTOM = "table_prefix_custom"
    XMLRPC_BLOCKED = "xmlrpc_blocked"

    def __str__(self) -> str:
        return str(self.value)
