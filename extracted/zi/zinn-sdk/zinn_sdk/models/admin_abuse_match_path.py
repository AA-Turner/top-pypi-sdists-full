from enum import StrEnum


class AdminAbuseMatchPath(StrEnum):
    BAN = "ban"
    CAPTURE = "capture"
    CARD = "card"
    CHECKOUT = "checkout"
    ORDER_CONTENT = "order_content"
    SIGNUP = "signup"
    SITE_DOMAIN = "site_domain"
    SWEEP = "sweep"

    def __str__(self) -> str:
        return str(self.value)
