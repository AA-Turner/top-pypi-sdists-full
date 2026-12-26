from enum import StrEnum


class EmailMarketingCampaignRefusalCode(StrEnum):
    ACCOUNT_ON_HOLD = "account_on_hold"
    ADD_YOUR_LINK = "add_your_link"
    DOMAIN_AUTH = "domain_auth"
    EMPTY = "empty"
    INCOMPLETE = "incomplete"
    MANAGED_DAILY_LIMIT = "managed_daily_limit"
    MANAGED_HELD = "managed_held"
    MANAGED_NO_CREDIT = "managed_no_credit"
    MANAGED_UNAVAILABLE = "managed_unavailable"
    NOT_INCLUDED = "not_included"
    NOT_OPEN = "not_open"
    PAUSED = "paused"
    POOL_WARMING = "pool_warming"
    POOL_WHITE_LABEL = "pool_white_label"
    QUOTA = "quota"
    REVIEW = "review"
    SENDER_UNVERIFIED = "sender_unverified"
    ZEROBOUNCE_KEY = "zerobounce_key"
    ZEROBOUNCE_OUTAGE = "zerobounce_outage"

    def __str__(self) -> str:
        return str(self.value)
