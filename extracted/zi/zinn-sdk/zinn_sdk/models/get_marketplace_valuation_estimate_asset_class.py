from enum import StrEnum


class GetMarketplaceValuationEstimateAssetClass(StrEnum):
    AMAZON_FBA = "amazon_fba"
    DOMAINS = "domains"
    ETSY_SHOPS = "etsy_shops"
    SHOPIFY_STORES = "shopify_stores"
    WEBSITES = "websites"

    def __str__(self) -> str:
        return str(self.value)
