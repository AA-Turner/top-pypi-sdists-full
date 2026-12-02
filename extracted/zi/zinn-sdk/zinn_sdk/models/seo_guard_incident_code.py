from enum import StrEnum


class SeoGuardIncidentCode(StrEnum):
    CANONICALS_CHANGED = "canonicals_changed"
    HOME_NOINDEX = "home_noindex"
    HOME_TITLE_MISSING = "home_title_missing"
    PAGE_NOINDEX = "page_noindex"
    ROBOTS_BLOCKS_GOOGLE = "robots_blocks_google"
    SITEMAP_ERROR = "sitemap_error"
    SITE_DOWN = "site_down"
    SSL_EXPIRING = "ssl_expiring"

    def __str__(self) -> str:
        return str(self.value)
