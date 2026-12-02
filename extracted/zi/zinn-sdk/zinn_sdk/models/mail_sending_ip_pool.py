from enum import StrEnum


class MailSendingIpPool(StrEnum):
    FREE = "free"
    MARKETING = "marketing"
    NEUTRAL = "neutral"
    PAYING = "paying"
    PBN = "pbn"
    PLATFORM = "platform"
    SYSTEM = "system"
    TRANSACTIONAL = "transactional"

    def __str__(self) -> str:
        return str(self.value)
