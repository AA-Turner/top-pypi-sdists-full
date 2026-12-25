from enum import StrEnum


class FirstRunStepKey(StrEnum):
    AD_ACCOUNT = "ad_account"
    BOARD = "board"
    CONTACTS = "contacts"
    FIRST_CARD = "first_card"
    FIRST_MAILBOX = "first_mailbox"
    FIRST_REPORT = "first_report"
    INSTALLED = "installed"
    LIST = "list"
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
