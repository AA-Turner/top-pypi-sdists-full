from enum import StrEnum


class SiteCmsTargetWriteAuthScheme(StrEnum):
    BEARER = "bearer"
    GHOST_ADMIN_JWT = "ghost_admin_jwt"
    HEADER = "header"
    PAYLOAD_API_KEY = "payload_api_key"
    SHOPIFY_TOKEN = "shopify_token"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
