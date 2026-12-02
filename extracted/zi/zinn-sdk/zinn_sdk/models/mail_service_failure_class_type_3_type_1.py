from enum import StrEnum


class MailServiceFailureClassType3Type1(StrEnum):
    CUSTOMER_DNS = "customer_dns"
    PLATFORM = "platform"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
