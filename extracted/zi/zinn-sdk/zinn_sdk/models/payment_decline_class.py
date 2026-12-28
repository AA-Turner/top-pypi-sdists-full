from enum import StrEnum


class PaymentDeclineClass(StrEnum):
    AUTHENTICATION = "authentication"
    BANK_DECLINED = "bank_declined"
    CARD_DETAILS = "card_details"
    CARD_EXPIRED = "card_expired"
    CARD_POSTCODE = "card_postcode"
    CARD_UNUSABLE = "card_unusable"
    CRYPTO_EXPIRED = "crypto_expired"
    INSUFFICIENT_FUNDS = "insufficient_funds"
    LIMIT = "limit"
    NO_METHOD = "no_method"
    OTHER_METHOD = "other_method"
    PROCESSING = "processing"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
