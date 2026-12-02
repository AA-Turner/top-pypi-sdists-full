from enum import StrEnum


class AdminSignupEmailCheckPath(StrEnum):
    GUEST_CHECKOUT = "guest_checkout"
    REGISTRATION = "registration"
    SEO_CONNECT = "seo_connect"

    def __str__(self) -> str:
        return str(self.value)
