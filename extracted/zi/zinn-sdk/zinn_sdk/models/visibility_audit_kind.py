from enum import StrEnum


class VisibilityAuditKind(StrEnum):
    AI_VISIBILITY = "ai_visibility"
    BACKLINKS = "backlinks"
    BRAND_MENTIONS = "brand_mentions"
    BRAND_SERP = "brand_serp"
    COMPETITORS = "competitors"
    DOMAIN_SCORE = "domain_score"
    KEYWORD_RESEARCH = "keyword_research"
    LINK_WATCH = "link_watch"
    LOCAL_RANK = "local_rank"
    ONPAGE = "onpage"
    PRODUCT_DATA = "product_data"
    RANK = "rank"
    REPUTATION = "reputation"

    def __str__(self) -> str:
        return str(self.value)
