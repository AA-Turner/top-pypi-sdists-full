from enum import StrEnum


class AddMarketplaceValuationRowBodyAssetClass(StrEnum):
    AMAZON_FBA = "amazon_fba"
    ETSY_SHOPS = "etsy_shops"
    SHOPIFY_STORES = "shopify_stores"
    WEBSITES = "websites"

    def __str__(self) -> str:
        return str(self.value)
