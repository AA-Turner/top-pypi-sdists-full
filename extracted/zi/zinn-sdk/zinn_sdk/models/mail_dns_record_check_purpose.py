from enum import StrEnum


class MailDnsRecordCheckPurpose(StrEnum):
    DISCOVERY = "discovery"
    DKIM = "dkim"
    DMARC = "dmarc"
    RECEIVE = "receive"
    SECURITY = "security"
    SPF = "spf"

    def __str__(self) -> str:
        return str(self.value)
