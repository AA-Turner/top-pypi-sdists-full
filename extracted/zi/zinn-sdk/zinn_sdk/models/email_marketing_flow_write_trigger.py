from enum import StrEnum


class EmailMarketingFlowWriteTrigger(StrEnum):
    CART_ABANDONED = "cart_abandoned"
    DATE = "date"
    LIST_JOIN = "list_join"
    POST_PURCHASE = "post_purchase"
    PRODUCT_VIEWED = "product_viewed"

    def __str__(self) -> str:
        return str(self.value)
