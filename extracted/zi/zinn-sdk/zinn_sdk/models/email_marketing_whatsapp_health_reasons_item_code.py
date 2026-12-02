from enum import StrEnum


class EmailMarketingWhatsappHealthReasonsItemCode(StrEnum):
    BUSINESS_VERIFICATION = "business_verification"
    DISPLAY_NAME_PENDING = "display_name_pending"
    DISPLAY_NAME_REJECTED = "display_name_rejected"
    META_OTHER = "meta_other"
    NO_APPROVED_TEMPLATE = "no_approved_template"
    PAYMENT_METHOD = "payment_method"
    PHONE_NOT_CONNECTED = "phone_not_connected"
    TOKEN_EXPIRED = "token_expired"

    def __str__(self) -> str:
        return str(self.value)
