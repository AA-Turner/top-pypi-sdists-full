from enum import StrEnum


class PartnerSiteFixRunRequestCode(StrEnum):
    AI_SITE_SPEEDUP = "ai_site_speedup"
    SEO_FIX_PACK_FULL = "seo_fix_pack_full"
    SEO_FIX_PACK_SMALL = "seo_fix_pack_small"

    def __str__(self) -> str:
        return str(self.value)
