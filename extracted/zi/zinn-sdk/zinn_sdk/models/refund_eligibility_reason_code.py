from enum import StrEnum


class RefundEligibilityReasonCode(StrEnum):
    AI_USAGE_EXCLUDED = "ai_usage_excluded"
    ALREADY_USED = "already_used"
    BEING_COMPLETED = "being_completed"
    CLOUD_EXCLUDED = "cloud_excluded"
    DOMAINS_FINAL = "domains_final"
    FULLY_REFUNDED = "fully_refunded"
    MONEY_BACK = "money_back"
    NOT_REFUNDABLE = "not_refundable"
    PRO_RATA = "pro_rata"
    WINDOW_PASSED = "window_passed"

    def __str__(self) -> str:
        return str(self.value)
