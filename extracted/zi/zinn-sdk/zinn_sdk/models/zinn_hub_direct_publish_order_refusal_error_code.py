from enum import StrEnum


class ZinnHubDirectPublishOrderRefusalErrorCode(StrEnum):
    NOT_LISTED = "not_listed"
    NOT_ORDERABLE = "not_orderable"
    PRICE_CHANGED = "price_changed"

    def __str__(self) -> str:
        return str(self.value)
