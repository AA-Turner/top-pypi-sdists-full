from enum import StrEnum


class AdsQsHostingFixCode(StrEnum):
    CDN_OFF = "cdn_off"
    OBJECT_CACHE_OFF = "object_cache_off"
    PAGE_CACHE_OFF = "page_cache_off"
    SPEED_REVIEW = "speed_review"

    def __str__(self) -> str:
        return str(self.value)
