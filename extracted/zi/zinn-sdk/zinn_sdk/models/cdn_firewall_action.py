from enum import StrEnum


class CdnFirewallAction(StrEnum):
    BLOCK = "block"
    CHALLENGE = "challenge"
    JS_CHALLENGE = "js_challenge"
    LOG = "log"
    MANAGED_CHALLENGE = "managed_challenge"

    def __str__(self) -> str:
        return str(self.value)
