from enum import StrEnum


class BulkSiteImportRowErrorCode(StrEnum):
    CDN_ACCOUNT_MISSING = "cdn_account_missing"
    CDN_ACCOUNT_NOT_CONNECTED = "cdn_account_not_connected"
    CDN_NEEDS_ACKNOWLEDGEMENT = "cdn_needs_acknowledgement"
    DOMAIN_DUPLICATE = "domain_duplicate"
    DOMAIN_EXISTS = "domain_exists"
    DOMAIN_INVALID = "domain_invalid"
    DOMAIN_MISSING = "domain_missing"
    INVALID_VALUE = "invalid_value"
    OVER_PLAN_LIMIT = "over_plan_limit"
    SITE_TYPE_MISSING = "site_type_missing"
    SUBDOMAIN_NEEDS_APEX = "subdomain_needs_apex"
    SUBDOMAIN_NEEDS_APEX_MANAGED = "subdomain_needs_apex_managed"
    TITLE_NEEDS_WORDPRESS = "title_needs_wordpress"
    UNKNOWN_CDN = "unknown_cdn"
    UNKNOWN_SITE_TYPE = "unknown_site_type"

    def __str__(self) -> str:
        return str(self.value)
