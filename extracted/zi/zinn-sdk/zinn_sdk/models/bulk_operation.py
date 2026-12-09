from enum import StrEnum


class BulkOperation(StrEnum):
    ACCOUNT_IMPORT = "account_import"
    APPLICATION_INSTALL = "application_install"
    BLUEPRINT_APPLY = "blueprint_apply"
    CANONICAL_WWW = "canonical_www"
    CDN_PURGE = "cdn_purge"
    CLEANER_SCHEDULE = "cleaner_schedule"
    CORE_UPDATE = "core_update"
    COUNTRY_LOCK = "country_lock"
    DELETE_FILE = "delete_file"
    FEATURED_IMAGE_BACKFILL = "featured_image_backfill"
    FIND_FILE = "find_file"
    FORCE_HTTPS = "force_https"
    HARDENING_APPLY = "hardening_apply"
    HARDENING_REVERT = "hardening_revert"
    MALWARE_CLEAN = "malware_clean"
    MALWARE_SCAN = "malware_scan"
    PHP_VERSION = "php_version"
    PLUGIN_ACTIVATE = "plugin_activate"
    PLUGIN_DEACTIVATE = "plugin_deactivate"
    PLUGIN_INSTALL = "plugin_install"
    PLUGIN_REMOVE = "plugin_remove"
    PLUGIN_UPDATE = "plugin_update"
    SECURITY_POLICY = "security_policy"
    SITE_CREATE = "site_create"
    SITE_DELETE = "site_delete"
    SITE_KEEP = "site_keep"
    SITE_MODE_SET = "site_mode_set"
    STACK_APPLY = "stack_apply"
    THEME_INSTALL = "theme_install"
    WP_AUTO_UPDATES = "wp_auto_updates"
    WP_SEARCH_REPLACE = "wp_search_replace"

    def __str__(self) -> str:
        return str(self.value)
