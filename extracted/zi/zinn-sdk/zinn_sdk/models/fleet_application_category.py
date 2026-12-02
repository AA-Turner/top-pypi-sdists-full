from enum import StrEnum


class FleetApplicationCategory(StrEnum):
    ANALYTICS = "analytics"
    BUSINESS = "business"
    CMS = "cms"
    COMMUNITY = "community"
    FILES = "files"
    FRAMEWORK = "framework"
    GALLERY = "gallery"
    HEADLESS_CMS = "headless_cms"
    LEARNING = "learning"
    MARKETING = "marketing"
    OTHER = "other"
    SHOP = "shop"
    WIKI = "wiki"

    def __str__(self) -> str:
        return str(self.value)
