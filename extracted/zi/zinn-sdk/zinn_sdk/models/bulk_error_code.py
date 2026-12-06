from enum import StrEnum


class BulkErrorCode(StrEnum):
    ALREADY_DELETED = "already_deleted"
    CAPABILITY_DENIED = "capability_denied"
    CREATE_REFUSED = "create_refused"
    CREDENTIALS_GONE = "credentials_gone"
    DOMAIN_PROBE_BUDGET = "domain_probe_budget"
    DOMAIN_TAKEN = "domain_taken"
    DRIVER_UNRESOLVED = "driver_unresolved"
    FILE_MISSING = "file_missing"
    FILE_NOT_REGULAR = "file_not_regular"
    INSTALL_FAILED = "install_failed"
    INVALID_ROW = "invalid_row"
    MIGRATION_REFUSED = "migration_refused"
    MIGRATION_UNAVAILABLE = "migration_unavailable"
    NEEDS_ADDON = "needs_addon"
    NOT_INSTALLED = "not_installed"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NOT_PHP = "not_php"
    NOT_SCHEDULED = "not_scheduled"
    NOT_SERVING = "not_serving"
    NOT_WORDPRESS = "not_wordpress"
    NO_CDN = "no_cdn"
    PAUSED = "paused"
    PHP_NOT_OFFERED = "php_not_offered"
    QUARANTINED = "quarantined"
    REFUSED = "refused"
    SITE_BUSY = "site_busy"
    SITE_MISSING = "site_missing"
    STOPPED = "stopped"
    UNKNOWN = "unknown"
    UNKNOWN_BLUEPRINT = "unknown_blueprint"
    UNSUPPORTED_PLATFORM = "unsupported_platform"
    VENDOR_REFUSED = "vendor_refused"

    def __str__(self) -> str:
        return str(self.value)
