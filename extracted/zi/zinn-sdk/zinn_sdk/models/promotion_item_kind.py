from enum import StrEnum


class PromotionItemKind(StrEnum):
    PROMOTION = "promotion"
    STANDING = "standing"

    def __str__(self) -> str:
        return str(self.value)
