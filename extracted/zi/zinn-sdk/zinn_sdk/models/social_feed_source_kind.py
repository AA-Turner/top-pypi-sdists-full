from enum import StrEnum


class SocialFeedSourceKind(StrEnum):
    JSON_FEED = "json_feed"
    RSS = "rss"
    SHOP_PRODUCTS = "shop_products"
    SITEMAP = "sitemap"
    WOO_PRODUCTS = "woo_products"
    WP_POSTS = "wp_posts"

    def __str__(self) -> str:
        return str(self.value)
