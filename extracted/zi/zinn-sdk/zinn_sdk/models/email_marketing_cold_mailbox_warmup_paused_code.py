from enum import StrEnum


class EmailMarketingColdMailboxWarmupPausedCode(StrEnum):
    VALUE_0 = ""
    WARMUP_BOUNCES = "warmup_bounces"
    WARMUP_SPAM = "warmup_spam"

    def __str__(self) -> str:
        return str(self.value)
