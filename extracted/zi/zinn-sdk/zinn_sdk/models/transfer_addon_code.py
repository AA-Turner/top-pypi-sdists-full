from enum import StrEnum


class TransferAddonCode(StrEnum):
    CONTENT_IMAGES = "content_images"
    CUSTOMER_PASSWORDS = "customer_passwords"
    PRESERVE_ORDER_IDS = "preserve_order_ids"
    SEO_URLS = "seo_urls"

    def __str__(self) -> str:
        return str(self.value)
