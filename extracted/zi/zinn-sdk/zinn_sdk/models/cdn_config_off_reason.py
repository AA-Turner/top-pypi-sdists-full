from enum import StrEnum


class CdnConfigOffReason(StrEnum):
    AWAITING_DELEGATION = "awaiting_delegation"
    AWAITING_DOMAIN = "awaiting_domain"
    CUSTOMER_CHOSE = "customer_chose"
    DISCONNECTED_ACCOUNT = "disconnected_account"
    HOSTED_EDGE = "hosted_edge"
    NO_PLAN_YET = "no_plan_yet"
    PARTNER_MOVE = "partner_move"
    PREVIEW_ADDRESS = "preview_address"
    UNKNOWN = "unknown"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
