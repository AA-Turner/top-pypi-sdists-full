from enum import StrEnum


class PluginSupportProduct(StrEnum):
    PAGE_BUILDER_SANDWICH = "page-builder-sandwich"
    TRANZLY = "tranzly"
    ZINN_ORDER_UPDATES = "zinn-order-updates"
    ZINN_SEO = "zinn-seo"

    def __str__(self) -> str:
        return str(self.value)
