from enum import StrEnum


class RegistrationRouteKey(StrEnum):
    CLOUDFLARE = "cloudflare"
    DEFAULT = "default"

    def __str__(self) -> str:
        return str(self.value)
