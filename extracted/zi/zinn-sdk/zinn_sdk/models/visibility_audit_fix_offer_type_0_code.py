from enum import StrEnum


class VisibilityAuditFixOfferType0Code(StrEnum):
    SEO_FIX_PACK_FULL = "seo_fix_pack_full"
    SEO_FIX_PACK_SMALL = "seo_fix_pack_small"

    def __str__(self) -> str:
        return str(self.value)
