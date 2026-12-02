from enum import StrEnum


class AdminNewsSubscriberSource(StrEnum):
    CHECKOUT = "checkout"
    FOOTER = "footer"
    NEWSLETTER_PAGE = "newsletter_page"
    SIGNUP = "signup"

    def __str__(self) -> str:
        return str(self.value)
