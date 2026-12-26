from enum import StrEnum


class TranslationSurface(StrEnum):
    ADMIN_UI = "admin_ui"
    AFFILIATE_BANNER = "affiliate_banner"
    AGED_DOMAIN_FACET = "aged_domain_facet"
    ALT_TEXT = "alt_text"
    BREADCRUMB = "breadcrumb"
    EMAIL = "email"
    EXTRA = "extra"
    HOLDER_PAGE = "holder_page"
    IMAGE = "image"
    KB = "kb"
    LISTING_COPY = "listing_copy"
    LISTING_FIELD = "listing_field"
    MARKETPLACE_VALUATION = "marketplace_valuation"
    META_DESCRIPTION = "meta_description"
    META_TITLE = "meta_title"
    NOTIFICATION = "notification"
    OFFER = "offer"
    OPEN_GRAPH = "open_graph"
    PAGE = "page"
    PLAN = "plan"
    PUSH = "push"
    SCHEMA = "schema"
    SITEMAP = "sitemap"
    SITE_CONTENT = "site_content"
    SITE_PANEL = "site_panel"
    SLUG = "slug"
    SMS = "sms"
    SURVEY = "survey"
    UI = "ui"
    ZARAZ_CONSENT = "zaraz_consent"
    ZINNHUB_OFFER = "zinnhub_offer"

    def __str__(self) -> str:
        return str(self.value)
