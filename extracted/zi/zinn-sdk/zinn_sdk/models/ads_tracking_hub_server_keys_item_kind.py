from enum import StrEnum


class AdsTrackingHubServerKeysItemKind(StrEnum):
    GA4_MP = "ga4_mp"
    LINKEDIN_CAPI = "linkedin_capi"
    META_CAPI = "meta_capi"
    OPENAI_CAPI = "openai_capi"
    PINTEREST_CAPI = "pinterest_capi"
    REDDIT_CAPI = "reddit_capi"
    TIKTOK_EVENTS = "tiktok_events"

    def __str__(self) -> str:
        return str(self.value)
