from enum import StrEnum


class ExtraPurchaseFailureClassType2Type1(StrEnum):
    CANCELLED = "cancelled"
    CANCELLED_BY_CUSTOMER = "cancelled_by_customer"
    NO_PAYMENT_METHOD = "no_payment_method"
    OTHER = "other"
    OUR_SIDE = "our_side"
    PAYMENT_DECLINED = "payment_declined"
    PAYMENT_NOT_COMPLETED = "payment_not_completed"
    REFUNDED = "refunded"
    REPRICED = "repriced"

    def __str__(self) -> str:
        return str(self.value)
