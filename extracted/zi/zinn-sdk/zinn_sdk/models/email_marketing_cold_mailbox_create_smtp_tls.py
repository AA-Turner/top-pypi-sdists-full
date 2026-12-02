from enum import StrEnum


class EmailMarketingColdMailboxCreateSmtpTls(StrEnum):
    IMPLICIT = "implicit"
    STARTTLS = "starttls"

    def __str__(self) -> str:
        return str(self.value)
