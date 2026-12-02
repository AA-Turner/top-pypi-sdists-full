from enum import StrEnum


class AdminAbuseIdentityBanCreateReasonCode(StrEnum):
    ABUSE = "abuse"
    FRAUD = "fraud"
    LEGAL = "legal"
    OTHER = "other"
    PHISHING = "phishing"
    SPAM = "spam"

    def __str__(self) -> str:
        return str(self.value)
