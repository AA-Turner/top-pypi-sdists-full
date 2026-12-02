from enum import StrEnum


class MailDomainIneligibleReasonType1(StrEnum):
    PLATFORM_ADDRESS = "platform_address"

    def __str__(self) -> str:
        return str(self.value)
