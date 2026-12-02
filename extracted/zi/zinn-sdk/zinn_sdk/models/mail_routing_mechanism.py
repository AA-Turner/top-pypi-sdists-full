from enum import StrEnum


class MailRoutingMechanism(StrEnum):
    CLOUDFLARE_ROUTING = "cloudflare_routing"
    EXTERNAL = "external"
    NONE = "none"
    ZINN_FORWARD = "zinn_forward"
    ZINN_MAILBOX = "zinn_mailbox"

    def __str__(self) -> str:
        return str(self.value)
