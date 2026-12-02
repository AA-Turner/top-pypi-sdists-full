from enum import StrEnum


class MailFreeTierUnavailableCause(StrEnum):
    HEADROOM = "headroom"
    RELAY = "relay"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
