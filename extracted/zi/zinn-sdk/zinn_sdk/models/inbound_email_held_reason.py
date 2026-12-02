from enum import StrEnum


class InboundEmailHeldReason(StrEnum):
    BLOCKED_SENDER = "blocked_sender"
    DUPLICATE = "duplicate"
    MAIL_LOOP = "mail_loop"
    SENDER_FLOOD = "sender_flood"

    def __str__(self) -> str:
        return str(self.value)
