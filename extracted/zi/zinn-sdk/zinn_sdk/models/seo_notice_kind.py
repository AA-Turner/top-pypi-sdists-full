from enum import StrEnum


class SeoNoticeKind(StrEnum):
    AI_MENTION_GAINED = "ai_mention_gained"
    AI_MENTION_LOST = "ai_mention_lost"
    BRAND_MENTION = "brand_mention"
    CREDIT_HOLD = "credit_hold"
    CREDIT_RESUMED = "credit_resumed"
    DEINDEXED = "deindexed"
    FORECAST_SHORT = "forecast_short"
    GUARD_INCIDENT = "guard_incident"
    GUARD_RESOLVED = "guard_resolved"
    LINK_LOST = "link_lost"
    LOW_BALANCE = "low_balance"
    RANK_DROP = "rank_drop"
    REVIEW_NEW = "review_new"
    REVIEW_RATING_DROP = "review_rating_drop"

    def __str__(self) -> str:
        return str(self.value)
