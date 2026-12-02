from enum import StrEnum


class SeoWorkEntryInputKind(StrEnum):
    BROKEN_LINK_FIXED = "broken_link_fixed"
    CONTENT_OPTIMISED = "content_optimised"
    IMAGE_ALT_ADDED = "image_alt_added"
    INDEXING_REQUESTED = "indexing_requested"
    INTERNAL_LINK_ADDED = "internal_link_added"
    ISSUE_RESOLVED = "issue_resolved"
    META_UPDATED = "meta_updated"
    REDIRECT_ADDED = "redirect_added"
    SCHEMA_ADDED = "schema_added"
    SITEMAP_SUBMITTED = "sitemap_submitted"

    def __str__(self) -> str:
        return str(self.value)
