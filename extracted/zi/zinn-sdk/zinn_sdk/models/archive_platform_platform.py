from enum import StrEnum


class ArchivePlatformPlatform(StrEnum):
    BLOGGER = "blogger"
    DOTNETNUKE = "dotnetnuke"
    DRUPAL = "drupal"
    FRONTPAGE = "frontpage"
    JOOMLA = "joomla"
    MAGENTO = "magento"
    OPENCART = "opencart"
    PRESTASHOP = "prestashop"
    SHOPIFY = "shopify"
    SQUARESPACE = "squarespace"
    STATIC_HTML = "static_html"
    TYPO3 = "typo3"
    UNKNOWN = "unknown"
    WIX = "wix"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
