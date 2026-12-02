from enum import StrEnum


class EmailMarketingColdMailboxCreateProvider(StrEnum):
    FASTMAIL = "fastmail"
    GMAIL = "gmail"
    ICLOUD = "icloud"
    IMAP_SMTP = "imap_smtp"
    YAHOO = "yahoo"
    ZOHO = "zoho"

    def __str__(self) -> str:
        return str(self.value)
