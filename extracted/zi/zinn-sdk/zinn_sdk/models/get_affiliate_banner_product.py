from enum import StrEnum


class GetAffiliateBannerProduct(StrEnum):
    ADS = "ads"
    AI_VISIBILITY = "ai-visibility"
    BRAND = "brand"
    CLOUD = "cloud"
    FOOTPRINT_FREE = "footprint-free"
    PLUGINS = "plugins"
    RESELLER = "reseller"
    SEO_AUTOPILOT = "seo-autopilot"
    SOCIAL = "social"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
