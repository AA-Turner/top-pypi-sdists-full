from enum import StrEnum


class NotificationConnectionLastDeliveryErrorCode(StrEnum):
    COULD_NOT_CHECK = "could_not_check"
    NOT_CONFIGURED = "not_configured"
    OUR_FAULT = "our_fault"
    THEIR_CREDENTIAL_REJECTED = "their_credential_rejected"
    THEIR_ENDPOINT_REFUSED = "their_endpoint_refused"
    THEIR_ENDPOINT_UNREACHABLE = "their_endpoint_unreachable"
    THEIR_RECIPIENT_REFUSED = "their_recipient_refused"
    VALUE_7 = ""

    def __str__(self) -> str:
        return str(self.value)
