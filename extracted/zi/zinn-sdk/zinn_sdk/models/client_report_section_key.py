from enum import StrEnum


class ClientReportSectionKey(StrEnum):
    ADS = "ads"
    AI_VISIBILITY = "ai_visibility"
    AUTHORITY = "authority"
    BACKLINKS = "backlinks"
    BACKUPS = "backups"
    BRAND_SERP = "brand_serp"
    COMPETITORS = "competitors"
    INDEX = "index"
    KEYWORD_RESEARCH = "keyword_research"
    LOCAL_RANK = "local_rank"
    MENTIONS = "mentions"
    ONPAGE = "onpage"
    PRODUCT_DATA = "product_data"
    RANK = "rank"
    REPUTATION = "reputation"
    UPTIME = "uptime"
    WORK = "work"

    def __str__(self) -> str:
        return str(self.value)
