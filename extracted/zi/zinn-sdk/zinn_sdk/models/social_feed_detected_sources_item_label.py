from enum import StrEnum


class SocialFeedDetectedSourcesItemLabel(StrEnum):
    FEED = "feed"
    PAGES = "pages"
    POSTS = "posts"
    PRODUCTS = "products"

    def __str__(self) -> str:
        return str(self.value)
