from enum import StrEnum


class SiteCmsTargetWritePreset(StrEnum):
    CUSTOM = "custom"
    DIRECTUS = "directus"
    GHOST = "ghost"
    PAYLOAD = "payload"
    SHOPIFY = "shopify"
    STRAPI = "strapi"
    VALUE_0 = ""
    WEBFLOW = "webflow"

    def __str__(self) -> str:
        return str(self.value)
