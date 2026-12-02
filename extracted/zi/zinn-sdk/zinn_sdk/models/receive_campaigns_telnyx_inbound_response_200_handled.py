from enum import StrEnum


class ReceiveCampaignsTelnyxInboundResponse200Handled(StrEnum):
    IGNORED = "ignored"
    NO_KEYWORD = "no_keyword"
    NO_MESSAGE_ID = "no_message_id"
    RECEIPT = "receipt"
    START = "start"
    STOP = "stop"
    UNKNOWN_MESSAGE = "unknown_message"
    UNKNOWN_STATUS = "unknown_status"

    def __str__(self) -> str:
        return str(self.value)
