from enum import StrEnum


class AppSumoBoardsClaimResultCode(StrEnum):
    CLAIMED_ELSEWHERE = "claimed_elsewhere"
    INVALID_TOKEN = "invalid_token"
    NOT_ACTIVE = "not_active"
    NOT_CLAIMED = "not_claimed"
    ORG_REQUIRED = "org_required"
    PLAN_MISSING = "plan_missing"
    UNKNOWN_LICENCE = "unknown_licence"

    def __str__(self) -> str:
        return str(self.value)
