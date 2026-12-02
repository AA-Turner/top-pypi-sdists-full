from enum import StrEnum


class MarketplacePayoutProofKind(StrEnum):
    ACCOUNT_EMAIL = "account_email"
    DOCUMENT = "document"
    EMAIL_LINK = "email_link"
    MICRO_TRANSACTION = "micro_transaction"
    NOT_REQUIRED = "not_required"
    PROVIDER_ONBOARDING = "provider_onboarding"
    SELF_DECLARED = "self_declared"
    SIGNED_MESSAGE = "signed_message"

    def __str__(self) -> str:
        return str(self.value)
