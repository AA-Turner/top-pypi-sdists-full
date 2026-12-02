from enum import StrEnum


class TicketTriageAutosendBlockedReason(StrEnum):
    AUTOMATED_MAIL = "automated_mail"
    CATEGORY_NOT_ELIGIBLE = "category_not_eligible"
    CONFIDENCE_NOT_HIGH = "confidence_not_high"
    DISABLED = "disabled"
    DRAFT_DNS_ADVICE_FORBIDDEN = "draft_dns_advice_forbidden"
    DRAFT_NOT_ENGLISH = "draft_not_english"
    DRAFT_PROMISES_REMEDY = "draft_promises_remedy"
    MODEL_SAYS_URGENT = "model_says_urgent"
    NO_SITE_DATA = "no_site_data"
    SEND_FAILED = "send_failed"
    TICKET_CLOSED = "ticket_closed"
    TICKET_HAS_INVOICE = "ticket_has_invoice"
    TICKET_IS_URGENT = "ticket_is_urgent"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
