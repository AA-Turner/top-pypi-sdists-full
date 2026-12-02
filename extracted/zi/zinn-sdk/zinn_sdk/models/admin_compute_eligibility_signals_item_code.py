from enum import StrEnum


class AdminComputeEligibilitySignalsItemCode(StrEnum):
    ABUSE_HISTORY = "abuse_history"
    CARD_COUNTRY_MISMATCH = "card_country_mismatch"
    DECLINED_PAYMENTS = "declined_payments"
    DISPOSABLE_EMAIL = "disposable_email"
    PAYMENT_DISPUTE = "payment_dispute"
    STAFF_FLAG = "staff_flag"

    def __str__(self) -> str:
        return str(self.value)
