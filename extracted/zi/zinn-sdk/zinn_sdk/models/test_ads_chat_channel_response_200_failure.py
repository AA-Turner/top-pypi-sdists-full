from enum import StrEnum


class TestAdsChatChannelResponse200Failure(StrEnum):
    BAD_URL = "bad_url"
    CHANNEL_GONE = "channel_gone"
    CHANNEL_UNREACHABLE = "channel_unreachable"
    OUR_FAULT = "our_fault"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
