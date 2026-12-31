from enum import StrEnum


class ZinnHubDirectPublishPageItemsItemArticleBy(StrEnum):
    BOTH = "both"
    BUYER = "buyer"
    SELLER = "seller"

    def __str__(self) -> str:
        return str(self.value)
