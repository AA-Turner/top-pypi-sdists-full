from enum import StrEnum


class AbuseCategory(StrEnum):
    COPYRIGHT = "copyright"
    CSAM = "csam"
    ILLEGAL_CONTENT = "illegal_content"
    MALWARE = "malware"
    NETWORK_ABUSE = "network_abuse"
    OTHER = "other"
    PHISHING = "phishing"
    SPAM = "spam"

    def __str__(self) -> str:
        return str(self.value)
