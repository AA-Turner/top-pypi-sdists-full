from enum import StrEnum


class ZinnHubDirectPublishPageItemsItemLinkLabel(StrEnum):
    MAY_BE_LABELLED = "may_be_labelled"
    NONE = "none"
    SPONSORED = "sponsored"

    def __str__(self) -> str:
        return str(self.value)
