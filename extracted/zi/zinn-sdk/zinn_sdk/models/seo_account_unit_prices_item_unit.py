from enum import StrEnum


class SeoAccountUnitPricesItemUnit(StrEnum):
    AI_PROMPT_RUN = "ai_prompt_run"
    AUDIT_PAGE = "audit_page"
    DOMAIN_REPORT = "domain_report"
    INDEX_CHECK = "index_check"
    KEYWORD_LIST = "keyword_list"
    LINK_CHECK = "link_check"
    RANK_CHECK = "rank_check"

    def __str__(self) -> str:
        return str(self.value)
