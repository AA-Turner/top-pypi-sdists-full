from enum import StrEnum


class ZinnHubDirectPublishOrderRefusalErrorCode(StrEnum):
    ARTICLE_BY_REFUSED = "article_by_refused"
    ARTICLE_REQUIRED = "article_required"
    NICHE_REFUSED = "niche_refused"
    NOT_LISTED = "not_listed"
    NOT_ORDERABLE = "not_orderable"
    PRICE_CHANGED = "price_changed"

    def __str__(self) -> str:
        return str(self.value)
