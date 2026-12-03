from enum import StrEnum


class FirstRunStepKey(StrEnum):
    AD_ACCOUNT = "ad_account"
    BOARD = "board"
    FIRST_MAILBOX = "first_mailbox"
    INSTALLED = "installed"
    LIVE = "live"
    MAILBOX = "mailbox"
    MONITOR = "monitor"
    PLAN = "plan"
    REACHABLE = "reachable"
    RESULT = "result"
    SENDER = "sender"
    SERVER = "server"
    SITE = "site"
    TEST_EMAIL = "test_email"
    WIDGET = "widget"

    def __str__(self) -> str:
        return str(self.value)
