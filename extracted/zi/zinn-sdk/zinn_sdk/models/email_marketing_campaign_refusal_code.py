from enum import StrEnum


class EmailMarketingCampaignRefusalCode(StrEnum):
    ACCOUNT_ON_HOLD = "account_on_hold"
    DOMAIN_AUTH = "domain_auth"
    EMPTY = "empty"
    INCOMPLETE = "incomplete"
    NOT_INCLUDED = "not_included"
    NOT_OPEN = "not_open"
    PAUSED = "paused"
    POOL_WARMING = "pool_warming"
    QUOTA = "quota"
    REVIEW = "review"
    SENDER_UNVERIFIED = "sender_unverified"
    ZEROBOUNCE_KEY = "zerobounce_key"
    ZEROBOUNCE_OUTAGE = "zerobounce_outage"

    def __str__(self) -> str:
        return str(self.value)
