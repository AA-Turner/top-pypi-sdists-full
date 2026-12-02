from enum import StrEnum


class ComputeTrialCreditReason(StrEnum):
    ALREADY_GRANTED = "already_granted"
    CARD_USED_ELSEWHERE = "card_used_elsewhere"
    EMAIL_NOT_VERIFIED = "email_not_verified"
    NOT_CUSTOMER = "not_customer"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NO_CARD = "no_card"
    NO_FX_RATE = "no_fx_rate"
    NO_POLICY = "no_policy"
    PAID_BEFORE = "paid_before"
    RESELLER_CLIENT = "reseller_client"
    USED_ELSEWHERE = "used_elsewhere"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
