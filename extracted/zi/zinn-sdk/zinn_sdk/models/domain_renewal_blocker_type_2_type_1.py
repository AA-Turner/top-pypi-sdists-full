from enum import StrEnum


class DomainRenewalBlockerType2Type1(StrEnum):
    AUTO_RENEW_OFF = "auto_renew_off"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NO_PAYMENT_METHOD = "no_payment_method"

    def __str__(self) -> str:
        return str(self.value)
