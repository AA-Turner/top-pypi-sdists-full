from enum import StrEnum


class CmsPresetKey(StrEnum):
    CUSTOM = "custom"
    DIRECTUS = "directus"
    GHOST = "ghost"
    PAYLOAD = "payload"
    SHOPIFY = "shopify"
    STRAPI = "strapi"
    WEBFLOW = "webflow"

    def __str__(self) -> str:
        return str(self.value)
